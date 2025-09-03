import logging
from abc import ABC, abstractmethod
from typing import Type, Optional, Any, Callable

from guardrails import register_validator

logger = logging.getLogger()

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
class LlmRagEvaluator:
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


