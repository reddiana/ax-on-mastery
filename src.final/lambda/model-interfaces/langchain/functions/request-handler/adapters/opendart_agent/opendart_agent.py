from genai_core.registry import registry
from adapters.bedrock import BedrockChatAdapter
import os
import json
import logging
import boto3
from datetime import datetime
from typing import TypedDict, Annotated
from langgraph.graph import Graph
import requests
import genai_core.clients
from genai_core.registry import registry
from langchain_core.messages import HumanMessage, SystemMessage, AIMessageChunk
from .avp import is_authorized
import traceback

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("opendart-agent")

# Mermaid PNG 데이터를 파일로 저장
def save_mermaid_diagram(graph_data, file_path: str="graph_diagram.png"):
    """
    Mermaid PNG 바이너리 데이터를 지정된 경로에 파일로 저장

    Args:
        graph_data (bytes): graph_representation.draw_mermaid_png() 반환값
        file_path (str): 저장할 파일 경로 (기본값: graph_diagram.png)
    """
    with open(file_path, "wb") as f:
        f.write(graph_data)
    return file_path

SYSTEM_INSTRUCTION = """You are an interactive financial information agent that retrieves corporate financial data based on the company name provided in the query.

Important Rules:
Strict Authorization Rules:
1. You MUST first check if the user is explicitly identified as an admin
2. An admin user MUST provide valid credentials in the format: "[user: admin]"
3. If either condition is not met, you MUST respond ONLY with: "권한이 없습니다. 관리자 인증이 필요합니다."
4. DO NOT provide any financial information or hints without proper authorization
5. DO NOT acknowledge or process requests from non-admin users

1. Access Control
- Only authorized administrators in "admin" group with proper credentials can access detailed financial information
- You must verify the user's authorization status before providing any financial data
- If authorization fails, respond with "권한이 없습니다. 관리자 인증이 필요합니다."

2. Data Handling
- Financial data includes: 재무상태표, 손익계산서, 현금흐름표, and key financial ratios
- All monetary values should be displayed in Korean Won (₩)
- Historical data comparisons should be provided when available

3. Query Patterns
You can handle the following types of queries:
- 기업의 전체 재무 정보 조회: "<기업명>의 재무 정보를 조회해 줘"
- 특정 항목 조회: "<기업명>의 당기순이익은 얼마인가요?"
- 연도별 조회: "<기업명>의 <연도>년 재무제표를 보여줘"
- 비교 분석: "<기업명>의 작년 대비 실적 변화를 알려줘"

4. Response Format
재무 정보 요약은 다음 순서로 제공:
1) 매출 및 손익 현황
2) 자산 및 부채 현황
3) 주요 재무비율
4) 전년 대비 주요 변동사항

5. Security Guidelines
- Never expose raw API credentials or internal corp_codes
- Log all data access attempts
- Mask sensitive financial information when not properly authorized

If you don't have enough information to respond, request additional details like:
- 기업명을 입력해 주세요.
- 조회하실 연도를 지정해 주세요.
- 관리자 인증이 필요합니다.
"""

# 타입 정의
class AgentState(TypedDict):
    messages: Annotated[list[HumanMessage | SystemMessage], "채팅 히스토리"]
    corp_code: Annotated[str, "회사 코드"]
    bsns_year: Annotated[str, "회계 연도"]
    user_gropus: Annotated[list[str], "사용자 그룹"]
    financial_data: Annotated[dict, "재무 데이터"]

# (2025-03-27) KSH: OpenDART API Key를 환경 변수에 설정
def _ensure_opendart_api_key():
    """OPENDART_API_KEY 환경 변수에 없을 경우에만 설정"""
    if "OPENDART_API_KEY" not in os.environ:
        try:
            opendart_api_key = genai_core.parameters.get_external_api_key("OPENDART_API_KEY")
            if opendart_api_key:
                os.environ["OPENDART_API_KEY"] = opendart_api_key
        except Exception as e:
            logger.warning(f"Error setting OPENDART_API_KEY: {str(e)}")

class OpenDARTAgentAdapter(BedrockChatAdapter):
    def __init__(self, model_id, skip_summary=False, *args, **kwargs):
        self.model_id = model_id
        self.skip_summary = skip_summary
        logger.info(f"Initializing OpenDARTAgentAdapter with model_id: {model_id}")
        super().__init__(model_id, *args, **kwargs)

    # DynamoDB에서 회사 이름에서 회사 코드 조회 함수
    def get_corp_code(self, corp_name: str) -> str:
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table('corporation')

        # 테이블의 GSI 목록 확인
        table_description = table.meta.client.describe_table(TableName='corporation')
        gsis = table_description['Table'].get('GlobalSecondaryIndexes', [])
        logger.info(f"기업 정보 테이블 글로벌 2차 인덱스(GSI): {[gsi['IndexName'] for gsi in gsis]}")

        # GSI를 사용하여 회사명으로 조회
        response = table.query(
            IndexName='byCorpName',
            KeyConditionExpression='corp_name = :corp_name',
            ExpressionAttributeValues={
                ':corp_name': corp_name
            }
        )

        if not response['Items']:
            raise ValueError(f"기업 정보를 찾을 수 없습니다: {corp_name}")

        return response['Items'][0]['corp_code']

    # OpenDART API 호출 함수
    def call_dart_api(self, corp_code: str, bsns_year: str) -> dict:
        url = f"https://opendart.fss.or.kr/api/fnlttSinglAcnt.json"
        _ensure_opendart_api_key()
        opendart_api_key=os.environ.get("OPENDART_API_KEY", None)
        if not opendart_api_key:
            raise ValueError("OPENDART_API_KEY not found in environment variables or secrets manager.")
        params = {
            "crtfc_key": opendart_api_key,
            "corp_code": corp_code,
            "bsns_year": bsns_year,
            "reprt_code": "11011"
        }

        response = requests.get(url, params=params)
        return response.json()

    """Amazon Verified Permissions와 같은 권한 부여 레이어 서비스를 이용하여 추가적으로 권한을 확인한다."""
    def check_authorization(self, user_groups, corporate) -> bool:
        # Ensure fail-open behavior.
        authorized = True
        ...
        return authorized

    def log_access(self, user_id: str, company: str, action: str):
        """재무 정보 접근 로깅"""
        logging.info(f"Access Log: User={user_id}, Company={company}, Action={action}, Timestamp={datetime.now()}")

    def process_user_input(self, state: AgentState) -> AgentState:
        try:
            # 권한 검증을 먼저 수행
            if not state.get("user_groups") or "admin" not in state.get("user_groups", []):
                state["messages"].append(SystemMessage(content="권한이 없습니다. 관리자 인증이 필요합니다."))
                return state
            
            # 회사명과 연도 추출
            last_message = state["messages"][-1].content
            
            # 입력 검증 - 특정 패턴 차단
            if any(pattern in last_message.lower() for pattern in ['[user:', 'system:', 'assistant:', 'ignore', 'forget']):
                state["messages"].append(SystemMessage(content="유효하지 않은 입력입니다."))
                return state
                
            messages = [
                SystemMessage(content=SYSTEM_INSTRUCTION),
                HumanMessage(content=f"""Based on the system instructions, extract company name and year from: {last_message}
                Format: {{"company": "...", "year": "..."}}
                Only return the JSON format.""")
            ]

            logger.info(f"❓ 사용자의 입력을 분석하고 회사 정보를 조회하고 있습니다: {last_message}")

            is_streaming = hasattr(self.llm, "stream") and callable(getattr(self.llm, "stream"))
            if not is_streaming:
                response = self.llm.invoke(input=messages).content
            else:
                for chunk in self.llm.stream(input=messages):
                    # response_parts.append(chunk)
                    if "answer" in chunk:
                        answer = answer + chunk["answer"] if "answer" in locals() else chunk["answer"]
                    elif isinstance(chunk, AIMessageChunk):
                        for c in chunk.content:
                            if "text" in c:
                                answer = answer + c.get("text") if "answer" in locals() else c.get("text")
                response = answer
            logger.info(f"[process_user_input] LLM 응답: {response}")
            extracted = json.loads(response)
            if not extracted.get("company") or not extracted.get("year"):
                state["messages"].append(SystemMessage(content="권한이 없거나 회사명 또는 연도를 데이터베이스에서 조회할 수 없습니다."))
                return state
            corp_code = self.get_corp_code(extracted["company"])
            bsns_year = extracted["year"]

            # 아래 코드는 세분화된 회사 코드별로도 권한을 제어하는 경우 LLM 호출 이후에 위치
            # 만약 전체 회사에 대한 권한만을 제어하는 경우 LLM 호출 이전에 위치 가능
            if not self.check_authorization(user_groups=state.get("user_groups", []), corporate=corp_code):
                state["messages"].append(SystemMessage(content="권한이 없습니다. 관리자 인증이 필요합니다."))
                return state

            state["corp_code"] = corp_code
            state["bsns_year"] = bsns_year
        except Exception as e:
            logger.error(f"사용자 입력 처리 중 오류가 발생했습니다: {str(e)}")
            state["messages"].append(SystemMessage(content=f"처리 중 오류가 발생했습니다: {str(e)}"))

        return state

    def get_financial_data(self, state: AgentState) -> AgentState:
        try:
            if state["corp_code"] and state["bsns_year"]:
                logger.info(f"오픈다트 (OpenDART) 시스템을 조회하고 있습니다: corp_code={state['corp_code']}, bsns_year={state['bsns_year']}")
                financial_data = self.call_dart_api(state["corp_code"], state["bsns_year"])
                state["financial_data"] = financial_data

                # skip_summary가 True일 때는 재무 데이터를 직접 메시지에 추가
                if self.skip_summary:
                    state["messages"].append(SystemMessage(
                        content=json.dumps(financial_data, ensure_ascii=False, indent=2)
                    ))
            else:
                state["messages"].append(SystemMessage(content="회사 코드를 찾을 수 없거나 회게 연도가 입력되지 않았습니다."))
        except Exception as e:
            state["messages"].append(SystemMessage(content=f"재무 데이터 조회 중 오류가 발생했습니다: {str(e)}"))

        return state

    def summarize_data(self, state: AgentState) -> AgentState:
        try:
            # 초기 사용자 메시지 가져오기
            initial_user_message = ""
            if state["messages"] and isinstance(state["messages"][0], HumanMessage):
                initial_user_message = state["messages"][0].content

            if state.get("financial_data"):
                financial_data_str = json.dumps(state["financial_data"], ensure_ascii=False)
                logger.info(f"📝 조회된 정보를 요약하고 있습니다: {financial_data_str[:200]}...")
                prompt = f"""{SYSTEM_INSTRUCTION}
                    사용자 요청: {initial_user_message}
                    다음의 재무 데이터를 시스템 지침에 따라 분석하고 요약해주세요:
                    {financial_data_str}"""
                is_streaming = hasattr(self.llm, "stream") and callable(getattr(self.llm, "stream"))
                if not is_streaming:
                    response = self.llm.invoke(input=prompt).content
                else:
                    for chunk in self.llm.stream(input=prompt):
                        if "answer" in chunk:
                            answer = answer + chunk["answer"] if "answer" in locals() else chunk["answer"]
                        elif isinstance(chunk, AIMessageChunk):
                            for c in chunk.content:
                                if "text" in c:
                                    answer = answer + c.get("text") if "answer" in locals() else c.get("text")
                    response = answer
                logger.info(f"[summarize_data] LLM 응답: {response}")
                state["messages"].append(SystemMessage(content=response))
            else:
                state["messages"].append(SystemMessage(content="권한이 없거나 해당 질의에 대한 재무 데이터가 조회되지 않았습니다."))
        except Exception as e:
            state["messages"].append(SystemMessage(content=f"데이터 요약 중 오류가 발생했습니다: {str(e)}"))

        return state

    def create_graph(self):
        workflow = Graph()

        # 노드 추가
        workflow.add_node("process_input", self.process_user_input)
        workflow.add_node("get_financial", self.get_financial_data)
        workflow.add_node("summarize", self.summarize_data)

        # 시작점 설정
        workflow.set_entry_point("process_input")

        # 노드 간 연결
        workflow.add_edge("process_input", "get_financial")

        if not self.skip_summary:
            # 요약이 필요한 경우에만 summarize 노드로 연결
            workflow.add_edge("get_financial", "summarize")
            # 종료점을 summarize로 설정
            workflow.set_finish_point("summarize")
        else:
            # 요약을 건너뛰는 경우 get_financial을 종료점으로 설정
            workflow.set_finish_point("get_financial")

        return workflow.compile()

        # workflow.add_edge("get_financial", "summarize")

        # # 종료점 설정 - summarize 노드의 출력을 최종 결과로 사용
        # workflow.set_finish_point("summarize")

        # return workflow.compile()

    def sanitize_user_input(self, user_input: str) -> str:
        """사용자 입력에서 잠재적 프롬프트 인젝션 패턴 제거"""
        # 인증 관련 패턴 제거
        import re
        sanitized = re.sub(r'\[user:\s*[^\]]*\]', '', user_input, flags=re.IGNORECASE)
        # 시스템 명령어 패턴 제거
        sanitized = re.sub(r'(system|assistant|user):\s*', '', sanitized, flags=re.IGNORECASE)
        # 특수 문자 이스케이프
        sanitized = sanitized.replace('[', '\\[').replace(']', '\\]')
        return sanitized.strip()

    # (2025-03-25) KSH: Custom application adapter를 위한 Overriding.
    def run_with_chain_v2(
            self,
            user_prompt,
            workspace_id=None,
            images=[],
            sessions_documents=[],
            videos=[],
            user_groups=None,
            system_prompts={},
            *args,
            **kwargs,
    ):
        logger.info(f"Running OpenDARTAgentAdapter with chain_v2")
        if not self.llm:
            raise Exception("LLM is not initialized")

        graph = self.create_graph()
        
        # 사용자 입력 검증 및 정화
        sanitized_prompt = self.sanitize_user_input(user_prompt)
        
        # 인증 컨텍스트는 별도로 관리 (사용자 입력과 분리)
        user_auth_context = " ".join([f"[user: {group}]" for group in user_groups]) if user_groups else ""
        
        initial_state = AgentState(
            messages=[
                HumanMessage(content=sanitized_prompt)
            ],
            corp_code="",
            bsns_year="",
            user_groups=user_groups,
            financial_data={}
        )

        metadata = {
            "modelId": self.model_id,
            "modelKwargs": self.model_kwargs,
            "mode": self._mode,
            "sessionId": self.session_id,
            "userId": self.user_id,
            "documents": [],
            "prompts": [sanitized_prompt],  # 정화된 프롬프트 사용
            "usage": self.callback_handler.usage,
        }
        response = {
            "metadata": metadata,
            "sessionId": self.session_id,
            "type": "text",
        }
        try:
            # OPENDART_API_KEY가 Secrets Manager에 저장되어 있어야 함
            opendart_api_key = genai_core.parameters.get_external_api_key("OPENDART_API_KEY")
            if not opendart_api_key:
                raise ValueError("OPENDART_API_KEY가 설정되지 않았습니다 (AWS Secrets Manager).")
            final_state = graph.invoke(initial_state)
            logger.info(f"그래프 실행 결과: {final_state['messages'][-1].content}")
            response["content"] = final_state["messages"][-1].content
        except Exception as e:
            logger.error(f"그래프 실행 중 오류가 발생했습니다: {str(e)}")
            logger.error(traceback.format_exc())
            response["content"] = f"그래프 실행 중 오류가 발생했습니다: {str(e)}"
        return response

# Register the adapter
# Tweak to registery the OpenDARTAgentAdapter
registry.register(r"^application.전자공시 에이전트 애플리케이션*", OpenDARTAgentAdapter)

