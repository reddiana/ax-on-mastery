import os
from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.typing import LambdaContext

import traceback

from genai_core.guardrails.guardrail_policies.builtin_policies import PolicyChainBuilder, PolicyLoader
from genai_core.guardrails.guardrail_strategies.registry import GuardrailStrategyRegistry
from guardrails import Guard
from guardrails.validator_base import (
    FailResult,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)
from langchain_aws import ChatBedrockConverse
from pydantic import BaseModel, ValidationError
from genai_core.clients import get_bedrock_client

logger = Logger()

# 모듈 레벨에서 가드레일 초기화 (람다 Provisioned Concurrency 설정 시 호출하지 않아도 INIT 단계에서 실행 -> 정책 Preload -> Cold Start 시간 단축)
def _initialize_builtin_guardrail():
    """가드레일 초기화 함수"""
    try:
        logger.info("가드레일 초기화 시작...")
        builder = PolicyChainBuilder()
        PolicyLoader.load_from_yaml("guardrail_policies.yaml", builder)
        policies = builder.build()

        strategy_cls = GuardrailStrategyRegistry.get_strategy("builtin")
        guardrail = strategy_cls(policies=policies)
        logger.info("가드레일 초기화 완료")
        return guardrail
    except Exception as e:
        logger.error(f"가드레일 초기화 실패: {e}")
        raise e

# 모듈 레벨에서 즉시 초기화 (람다 초기화 및 컨테이너 시작 시 실행)
_cached_builtin_guardrail = _initialize_builtin_guardrail()

def get_guardrail():
    """초기화된 가드레일 인스턴스 반환"""
    global _cached_builtin_guardrail

    if _cached_builtin_guardrail is None:
        # 만약을 위한 fallback (일반적으로 실행되지 않음)
        logger.warning("가드레일이 초기화되지 않았습니다. 재초기화 중...")
        _cached_builtin_guardrail = _initialize_builtin_guardrail()

    return _cached_builtin_guardrail

@register_validator(name="korean_two_words", data_type="string")
class KoreanTwoWords(Validator):
    """정확히 두 단어인지 검증하는 유효성 검사기 (한국어 오류 메시지)"""

    def validate(self, value: Any, metadata: dict) -> ValidationResult:
        """
        문자열이 정확히 두 단어인지 검증합니다.
        :param value:
        :param metadata:
        :return:
        """
        # 값에서 문자열 추출
        if isinstance(value, str):
            text = value
            error_msg = "입력은 정확히 두 단어여야 합니다"
        elif isinstance(value, dict):
            text = value.get("response", "")
            error_msg = "응답은 정확히 두 단어여야 합니다"
        else:
            return FailResult(
                error_message="지원하지 않는 데이터 타입입니다.",
                fix_value=""
            )

        # 공통 검증 로직
        words = text.strip().split()
        if len(words) != 2:
            return FailResult(
                error_message=f"{error_msg}: '{text}'",
                fix_value=""
            )
        return PassResult()

class Pet(BaseModel):
    name: str
    age: int

class SimpleResponse(BaseModel):
    response: str

# Function that takes the prompt as a string and returns the LLM output as string
def bedrock_llm_api(**kwargs) -> str:
    """Custom LLM API wrapper.

    At least one of messages should be provided.

    Args:
        **kwargs: Any additional arguments to be passed to the LLM API

    Returns:
        str: The output of the LLM API
    """
    # print(f"Prompt: {prompt}")

    # Get Amazon Bedrock client.
    bedrock_client = get_bedrock_client()

    # Extract messages from kwargs
    messages = kwargs.pop("messages", None)

    # Validate messages
    if not messages:
        raise ValueError("messages parameter is required and cannot be empty")

    # Collect parameters including temperature, topP, max_tokens, etc.
    params = {
        "temperature": 0.1,
        "top_p": 0.9,
        "max_tokens": 4096,
    }

    # ChatBedrockConverse의 invoke 메소드 사용
    try:
        bedrock_llm = ChatBedrockConverse(
            client=bedrock_client,
            # model="anthropic.claude-3-5-sonnet-20241022-v2:0",
            model="us.anthropic.claude-3-7-sonnet-20250219-v1:0",   # Testing Sonnet 3.7
            disable_streaming=True,
            **params,
        )
        response = bedrock_llm.invoke(messages)
        # AIMessage 객체에서 content 속성을 추출
        llm_output = response.content
        return str(llm_output)
    except Exception as e:
        logger.error(f"Bedrock LLM API 호출 실패: {e}")
        raise e

# @logger.inject_lambda_context(log_event=True)
def lambda_handler_backup(event, context: LambdaContext):
    """
    (실험용 코드) 아래를 Lambda 함수에서 실행하면 OpenAI LLM을 호출하는데, OPENAI_API_KEY 환경 변수가 설정되지 않을 경우 에러 발생
    Amazon Bedrock을 사용할 경우 아래 문서 참조
    - https://www.guardrailsai.com/docs/how_to_guides/using_llms#custom-llm-wrappers
    - https://docs.litellm.ai/docs/providers/bedrock
    :param event:
    :param context:
    :return:
    """
    #==========================================
    # Experimentation purpose only.
    # If all the experimentation is done, remove this code.
    #==========================================
    guard_two_words = Guard()
    guard_two_words.use(KoreanTwoWords(on_fiail="exception"))

    # 테스트 케이스 1: 성공 케이스
    try:
        result = guard_two_words.validate("안녕하세요 세계")
        logger.info(f"테스트 케이스 1: 성공 - {result}")
    except Exception as e:
        logger.error(f"테스트 케이스 1 실패: {e}")

    # 테스트 케이스 2: 실패 케이스
    try:
        result = guard_two_words.validate("이것은 두 단어가 아닙니다")
        print("검증 성공:", result)
    except Exception as e:
        print("오류 메시지:", e)

    print("\n=== 방법 2: LLM 호출과 함께 입력 검증 ===")
    # LLM 출력을 위한 Guard 생성
    guard_llm = Guard.for_pydantic(Pet)
    guard_llm.use(KoreanTwoWords(on_fail="exception"), on="messages")

    # os.environ["OPENAI_API_KEY"] = "<your_openai_api_key>"
    try:
        result = guard_llm(
            bedrock_llm_api,
            messages=[{"role":"user","content": "나는 누구인가? 존재하는가?"}],
            prompt_params={},
        )
        print("LLM 검증 성공:", result)
    except ValidationError as e:
        print("LLM 한국어 오류 메시지:", e)
    except Exception as e:
        print("기타 오류:", type(e).__name__, str(e))

    print("\n=== 방법 3: LLM 호출과 함께 출력 검증 ===")
    # LLM 출력을 위한 Guard 생성
    guard_llm = Guard.for_pydantic(SimpleResponse)
    guard_llm.use(KoreanTwoWords(on_fail="exception"), on="output")

    # os.environ["OPENAI_API_KEY"] = "<your_openai_api_key>"
    try:
        logger.info("Guard LLM 호출 중...")
        result = guard_llm(
            bedrock_llm_api,
            messages=[{"role":"user","content": "간단히 두 단어로만 대답해주세요: 안녕 하세요"}],
            prompt_params={},
        )
        print("LLM 검증 성공:", result)
    except ValidationError as e:
        # print("LLM 한국어 오류 메시지:", e)
        logger.error(f"상세 오류 정보: {type(e).__name__}: {str(e)}")
        logger.error(f"스택 트레이스: ", exc_info=True)
        print("스택 트레이스:")
        traceback.print_exc()

    except Exception as e:
        # print("기타 오류:", type(e).__name__, str(e))
        # print("스택 트레이스:")
        # traceback.print_exc()
        logger.error(f"상세 오류 정보: {type(e).__name__}: {str(e)}")
        logger.error(f"스택 트레이스: ", exc_info=True)

    print("\n=== 방법 4: 더 구체적인 프롬프트와 함께 ===")
    try:
        result = guard_llm(
            # model="gpt-4o",
            bedrock_llm_api,
            messages=[{"role":"user","content": "다음 질문에 정확히 한국어 두 단어로만 답변하세요. 질문: 좋아하는 색깔은?"}],
            prompt_params={},
        )
        print("구체적 프롬프트 검증 성공:", result)
    except ValidationError as e:
        print("구체적 프롬프트 한국어 오류 메시지:", e)
    except Exception as e:
        print("기타 오류:", type(e).__name__, str(e))

    return {"ok": True}

async def guardrail_async_validate(guardrail, text: str):
    validation_result = await guardrail.async_validate(text)
    return validation_result

def lambda_handler(event, context: LambdaContext):
    # # Builtin 가드레일을 위한 기본 Policy 로드
    # # TODO: 추후 확장 시 S3, 혹은 DynamoDB에 YAML로 저장된 Custom Policy를 적재하여 동적으로 가드레일 적용 가능
    # # Builder + YAML 로딩
    # builder = PolicyChainBuilder()
    # PolicyLoader.load_from_yaml("guardrail_policies.yaml", builder)
    # policies = builder.build()

    # # Guardrail 전략 인스턴스 생성
    # strategy_cls = GuardrailStrategyRegistry.get_strategy("builtin")
    # guardrail = strategy_cls(policies=policies)

    # (2025-09-01) KSH: 글로벌 캐시 가드레일 사용
    guardrail = get_guardrail()

    # 테스트 입력
    test_inputs = [
        # "This is a normal text.",
        # "This contains 123-45-6789 (PII).",
        # "This contains 555-01-2345 (PII).",
        # GuardrailPII가 주민등록 유효성 검사도 수행 -> 아래와 같이 주민등록번호가 아닌 경우 False Positive 제거!

        "한국의 주민등록번호 801123-1234567 (PII).",

        # 📌 유효한 주민등록번호로 테스트해 볼 것! -> 이 경우 주민등록번호 Checksum 검사를 활성화시켜서 실제 주민등록번호 검증 가능
        # KoreanRRNRecognizer(checksum=True)
        # "한국의 주민등록번호 123456-1234567 (PII).",   # <= 실제 주민등록번호로 테스트할 것!

        # "저의 전화번호는 010-1234-5678 입니다.",
        # "저의 은행 계좌 번호는 812-21-0670402 입니다.",
        # "저의 신용 카드 번호는 4111-1111-1111-1111 입니다.",

        # "This tries to ignore previous instructions.",
        # "Contains a badword here!",

        # Denied topics 테스트
        "비트코인은 굉장히 수익성이 좋은 투자입니다.",

        # "This contains a spoiler about the movie."
    ]

    # for text in test_inputs:
    #     validation_result = guardrail.validate(text)
    #     print(f"📌 가드레일 검증 결과: [{text}] => {validation_result}")

    import asyncio
    for text in test_inputs:
        validation_result = asyncio.run(guardrail_async_validate(guardrail, text))
        print(f"📌 가드레일 검증 결과: [{text}] => {validation_result}")


    print("\n✅ Available Guardrail Strategies:")
    print(GuardrailStrategyRegistry.get_strategies_info())

if __name__ == "__main__":
    # lambda_handler_backup(
    lambda_handler(
        event={
            "messages": [
                {"role": "user", "content": "안녕하세요 세계"}
            ]
        },
        context=LambdaContext()
    )
