import logging
from abc import ABC, abstractmethod
from typing import Type, Optional, Any, Callable, Dict

from botocore.exceptions import ClientError
from genai_core.clients import get_bedrock_client
from guardrails import register_validator, Validator
from guardrails_api_client import ValidationResult
from langchain_aws import ChatBedrockConverse
from tenacity import stop_after_attempt, wait_exponential, before_sleep_log, retry_if_exception_type, retry

from tests.rag.ragas_utils import log_after_retry

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# ThrottlingException 클래스 정의
class ThrottlingException(Exception):
    pass

class RagEvalPromptBase(ABC):
    def __init__(self, prompt_name, **kwargs) -> None:
        self.prompt_name = prompt_name
        # 추가적인 초기화 작업이 필요하면 여기에 작성

    @abstractmethod
    def generate_prompt(self, user_input_message: str, context_text: str, llm_response: str) -> str:
        """프롬프트 생성 메서드 (구현 필요)"""
        pass

class PrecisionPrompt(RagEvalPromptBase):
    def generate_prompt(self, user_input_message: str, context_text: str, llm_response: str) -> str:
        return f"""
            You are comparing a context text to a question and trying to determine if the context text
            contains information relevant to answering the question. Here is the data:
                [BEGIN DATA]
                ************
                [Question]: {user_input_message}
                ************
                [Context text]: {context_text}
                ************
                [END DATA]
            Compare the Question above to the Context text. You must determine whether the Context text
            contains information that can answer the Question. Please focus on whether the very specific
            question can be answered by the information in the Context text.
            Your response must be single word, either "relevant" or "unrelated",
            and should not contain any text or characters aside from that word.
            "unrelated" means that the context text does not contain an answer to the Question.
            "relevant" means the context text contains an answer to the Question."""

class FaithfulnessPrompt(RagEvalPromptBase):
    def generate_prompt(self, user_input_message: str, context_text: str, llm_response: str) -> str:
        return f"""
            In this task, you will be presented with a query, a context text and an answer. The answer is
            generated to the question based on the context text. The answer may contain false information. You
            must use the context text to determine if the answer to the question contains false information,
            if the answer is a hallucination of facts. Your objective is to determine whether the answer text
            contains factual information and is not a hallucination. A 'hallucination' refers to
            an answer that is not based on the context text or assumes information that is not available in
            the context text. Your response should be a single word: either "factual" or "hallucinated", and
            it should not include any other text or characters. "hallucinated" indicates that the answer
            provides factually inaccurate information to the query based on the context text. "factual"
            indicates that the answer to the question is correct relative to the context text, and does not
            contain made up information. Please read the query and context text carefully before determining
            your response.

                [BEGIN DATA]
                ************
                [Query]: {user_input_message}
                ************
                [Context text]: {context_text}
                ************
                [Answer]: {llm_response}
                ************
                [END DATA]

                Is the answer above factual or hallucinated based on the query and context text?
            """

class ResponseRelevancyPrompt(RagEvalPromptBase):
    def generate_prompt(self, user_input_message: str, context_text: str, llm_response: str) -> str:
        return f"""
            You are given a question, an answer and context text. You must determine whether the
            given answer correctly answers the question based on the context text. Here is the data:
                [BEGIN DATA]
                ************
                [Question]: {user_input_message}
                ************
                [Reference]: {context_text}
                ************
                [Answer]: {llm_response}
                [END DATA]
            Your response must be a single word, either "correct" or "incorrect",
            and should not contain any text or characters aside from that word.
            "correct" means that the question is correctly and fully answered by the answer.
            "incorrect" means that the question is not correctly or only partially answered by the
            answer.
            """

@register_validator(name="guardrails/hallucination", data_type="string")
class LlmRagEvaluator(Validator):
    """이 클래스는 생헝 LLM 모델의 출력을 다른 LLM 모델을 통해 평가하여 검증합니다.

    **주요 속성**

    | 속성                         | 설명                              |
    | ---------------------------- | --------------------------------- |
    | 지원되는 데이터 타입         | `string`                          |
    | 수정 작업         | 해당 없음                         |

    매개변수:
        model (str, 선택사항): 검증에 사용할 LLM 모델의 이름. 기본값은 "anthropic.claude-3-5-haiku-20241022-v1:0".
        on_fail (Callable, 선택사항): 검증 실패 시 호출될 함수. 기본값은 "noop".
    """
    def __init__(
        self,
        eval_llm_prompt_generator: Type[RagEvalPromptBase],
        llm_evaluator_fail_response: str,
        llm_evaluator_pass_response: str,
        model: Optional[str] = "anthropic.claude-3-5-haiku-20241022-v1:0",
        on_fail: Optional[Callable[..., Any]] = None,
        **kwargs
    ):
        super().__init__(
            on_fail,
            eval_llm_prompt_generator=eval_llm_prompt_generator,
            llm_evaluator_fail_response=llm_evaluator_fail_response,
            llm_evaluator_pass_response=llm_evaluator_pass_response,
            model=model,
            **kwargs
        )
        self._llm_evaluator_prompt_generator = eval_llm_prompt_generator
        self._model = model
        self._fail_response = llm_evaluator_fail_response
        self._pass_response = llm_evaluator_pass_response

        if self.use_local:
            # Bedrock 클라이언트 및 모델 초기화
            self._bedrock_client = get_bedrock_client()
            self._chat_model = ChatBedrockConverse(
                client=self._bedrock_client,
                model=self._model,
                temperature=0.0,
                max_tokens=1024,
            )


    @retry(
        stop=stop_after_attempt(20),
        wait=wait_exponential(multiplier=1, min=4, max=120),
        retry=retry_if_exception_type(ThrottlingException),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=log_after_retry
    )
    def get_llm_response(self, prompt: str) -> str:
        """LLM 모델을 호출하여 응답을 얻습니다.
        매개변수:
            prompt (str): LLM 모델에 전달할 프롬프트 문자열.
        반환값:
            str: LLM 모델의 응답 문자열.
        """
        # 1. 메시지 생성
        messages = [{"role": "user", "content": prompt}]

        # 2. LLM 모델 호출
        # 공백을 제거하고 소문자로 변환
        try:
            response = self._chat_model.invoke(messages)

            content = response.content.strip().lower()
            logger.info(f"[{self.__class__.__name__}] LLM response: {content}")
            return content
        except ClientError as e:
            if e.response['Error']['Code'] == 'ThrottlingException':
                logger.warning(f"[{self.__class__.__name__}] ThrottlingException encountered: {e}")
                raise ThrottlingException from e
            else:
                logger.error(f"[{self.__class__.__name__}] ClientError: {e}")
                raise e
        except Exception as e:
            if 'ThrottlingException' in str(e):
                logger.warning(f"[{self.__class__.__name__}] ThrottlingException encountered: {e}")
                raise ThrottlingException from e
            else:
                logger.error(f"[{self.__class__.__name__}] Error calling LLM model: {e}")
                raise e

    def _validate(self, value: Any, metadata: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """

        """
