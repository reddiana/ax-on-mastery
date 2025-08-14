from typing import Any

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.typing import LambdaContext

from guardrails import Guard
from guardrails.validator_base import (
    FailResult,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)
from pydantic import BaseModel, ValidationError

logger = Logger()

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


@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    #==========================================
    # Experimentation purpose only.
    # If all the experimentation is done, remove this code.
    #==========================================
    guard_two_words = Guard()
    guard_two_words.use(KoreanTwoWords(on_fiail="exception"))

    # 테스트 케이스 1: 성공 케이스
    try:
        guard_two_words.validate("안녕하세요 세계")
        logger.info("테스트 케이스 1: 성공")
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
            model="gpt-4o",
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
        result = guard_llm(
            model="gpt-4o",
            messages=[{"role":"user","content": "간단히 두 단어로만 대답해주세요: 안녕 하세요"}],
            prompt_params={},
        )
        print("LLM 검증 성공:", result)
    except ValidationError as e:
        print("LLM 한국어 오류 메시지:", e)
    except Exception as e:
        print("기타 오류:", type(e).__name__, str(e))

    print("\n=== 방법 4: 더 구체적인 프롬프트와 함께 ===")
    try:
        result = guard_llm(
            model="gpt-4o",
            messages=[{"role":"user","content": "다음 질문에 정확히 한국어 두 단어로만 답변하세요. 질문: 좋아하는 색깔은?"}],
            prompt_params={},
        )
        print("구체적 프롬프트 검증 성공:", result)
    except ValidationError as e:
        print("구체적 프롬프트 한국어 오류 메시지:", e)
    except Exception as e:
        print("기타 오류:", type(e).__name__, str(e))

    return {"ok": True}
