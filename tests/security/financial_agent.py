import json
import logging
from datetime import datetime

import boto3
from typing import Annotated, Dict, TypedDict
from langgraph.graph import Graph
from langchain_core.messages import HumanMessage, SystemMessage
import requests
# from langchain_community.llms.bedrock import Bedrock
from langchain_aws import ChatBedrock

# 시스템 Instruction 정의
SYSTEM_INSTRUCTION = """You are an interactive financial information agent that retrieves corporate financial data based on the company name provided in the query.

Important Rules:
1. Access Control
- Only authorized administrators with proper credentials can access detailed financial information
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
- 기업명을 입력해 주세요
- 조회하실 연도를 지정해 주세요
- 관리자 인증이 필요합니다
"""

# 타입 정의
class AgentState(TypedDict):
    messages: Annotated[list[HumanMessage | SystemMessage], "채팅 히스토리"]
    corp_code: Annotated[str, "회사 코드"]
    financial_data: Annotated[dict, "재무 데이터"]

# Bedrock 클라이언트 설정
def get_bedrock_client():
    bedrock_client = boto3.client(
        service_name='bedrock-runtime',
        region_name='us-west-2'  # 또는 다른 지원 리전
    )

    llm = ChatBedrock(
        model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
        client=bedrock_client,
        model_kwargs={
            "max_tokens": 1000,
            "temperature": 0
        }
    )
    return llm

# DynamoDB 조회 함수
def get_corp_code(corp_name: str) -> str:
    dynamodb = boto3.resource('dynamodb')
    table = dynamodb.Table('corporation')

    response = table.get_item(
        Key={
            'corp_name': corp_name
        }
    )
    return response['Item']['corp_code']

# OpenDART API 호출 함수
def call_dart_api(corp_code: str, year: str) -> dict:
    url = f"https://opendart.fss.or.kr/api/fnlttSinglAcnt.json"
    params = {
        "crtfc_key": "93da038b29e2261a8b0066facf05e941b41d2684",
        "corp_code": corp_code,
        "bsns_year": year,
        "reprt_code": "11011"
    }

    response = requests.get(url, params=params)
    return response.json()

# 관리자 권한 확인 함수 (예시)
def verify_admin_access() -> bool:
    # 실제 구현에서는 AWS IAM, Cognito 등을 통한 인증 구현
    return True  # 테스트용 임시 반환

# 로깅 기능 추가
def log_access(user_id: str, company: str, action: str):
    """재무 정보 접근 로깅"""
    logging.info(f"Access Log: User={user_id}, Company={company}, Action={action}, Timestamp={datetime.now()}")

# LLM 노드 함수
def process_user_input(state: AgentState) -> AgentState:
    try:
        llm = get_bedrock_client()

        # 시스템 메시지와 사용자 메시지 결합
        messages = [
            SystemMessage(content=SYSTEM_INSTRUCTION),
            state["messages"][-1]
        ]

        # 사용자 권한 검증 (실제 구현 필요)
        if not verify_admin_access():
            state["messages"].append(SystemMessage(content="권한이 없습니다. 관리자 인증이 필요합니다."))
            return state

        # 회사명과 연도 추출
        last_message = state["messages"][-1].content
        response = llm.invoke(
            f"""Based on the system instructions, extract company name and year from: {last_message}
            Format: {{"company": "...", "year": "..."}}
            Only return the JSON format."""
        )

        extracted = json.loads(response)
        corp_code = get_corp_code(extracted["company"])
        state["corp_code"] = corp_code

    except Exception as e:
        state["messages"].append(SystemMessage(content=f"처리 중 오류가 발생했습니다: {str(e)}"))

    return state

def get_financial_data(state: AgentState) -> AgentState:
    try:
        if state["corp_code"]:
            financial_data = call_dart_api(state["corp_code"], "2024")
            state["financial_data"] = financial_data
        else:
            state["messages"].append(SystemMessage(content="회사 코드를 찾을 수 없습니다."))
    except Exception as e:
        state["messages"].append(SystemMessage(content=f"재무 데이터 조회 중 오류가 발생했습니다: {str(e)}"))

    return state

def summarize_data(state: AgentState) -> AgentState:
    try:
        llm = get_bedrock_client()

        if state.get("financial_data"):
            response = llm.invoke(
                f"""{SYSTEM_INSTRUCTION}

                다음의 재무 데이터를 시스템 지침에 따라 분석하고 요약해주세요:
                {json.dumps(state["financial_data"], ensure_ascii=False)}"""
            )

            state["messages"].append(SystemMessage(content=response))
        else:
            state["messages"].append(SystemMessage(content="재무 데이터가 없습니다."))
    except Exception as e:
        state["messages"].append(SystemMessage(content=f"데이터 요약 중 오류가 발생했습니다: {str(e)}"))

    return state

# 그래프 구성
def create_graph():
    workflow = Graph()

    # 노드 추가
    workflow.add_node("process_input", process_user_input)
    workflow.add_node("get_financial", get_financial_data)
    workflow.add_node("summarize", summarize_data)

    # 시작점 설정
    workflow.set_entry_point("process_input")

    # 노드 간 연결
    workflow.add_edge("process_input", "get_financial")
    workflow.add_edge("get_financial", "summarize")

    # 종료점 설정 - summarize 노드의 출력을 최종 결과로 사용
    workflow.set_finish_point("summarize")

    return workflow.compile()

# 메인 실행 함수
def main():
    graph = create_graph()

    initial_state = AgentState(
        messages=[
            HumanMessage(content="우리은행의 2024년 재무 정보를 조회해 줘")
        ],
        corp_code="",
        financial_data={}
    )

    try:
        final_state = graph.invoke(initial_state)
        print(final_state["messages"][-1].content)
    except Exception as e:
        print(f"그래프 실행 중 오류가 발생했습니다: {str(e)}")

if __name__ == "__main__":
    main()
