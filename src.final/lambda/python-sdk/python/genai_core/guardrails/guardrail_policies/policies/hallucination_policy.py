"""
Hallucination Policy implementation.
"""
import logging

from guardrails import OnFailAction
from guardrails import Guard, AsyncGuard
from .policy import Policy
from genai_core.guardrails.guardrail_policies.validators.hallucination import (
    LlmRagEvaluator,
    FaithfulnessPrompt
)
from genai_core.guardrails.guardrail_policies.validators.hallucination.evaluator_response import EvaluatorResponse

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class HallucinationPolicy(Policy):
    """
    5. Hallucination Policy

    LLM의 응답이 컨텍스트에 근거한 것인지 평가합니다.

    📌 (참고) 현재는 Response -> Context 비교인 Faithfulness만 판단합니다.
    그 이유는 Context가 주어지지 않았을 때 User Question과 Response 간의 관련성(Relevancy)을 판단하는 것이 근원적인 LLM의 한계와 직결되기 때문입니다.
    즉, Context 없이 사용자 질문에 대한 LLM의 응답의 신뢰성을 또 다른 LLM에 묻는 것은 끝없는 순환 논리로 이어질 수 있습니다.

    ResponseRelevance는 위의 고려 사항에 대한 의사 결정이 이루어졌을 때, 그리고 Precision은 필요한 시점에 추가될 수 있습니다.
    """

    def __init__(self, model="anthropic.claude-3-5-haiku-20241022-v1:0", **kwargs):
        self.model = model
        super().__init__(**kwargs)

    def _setup_guard(self):
        hallucination_validator = LlmRagEvaluator(
            evaluation_type=FaithfulnessPrompt("faithfulness_judge_llm"),
            llm_evaluator_fail_response=EvaluatorResponse.FAITHFULNESS_HALLUCINATED.value,
            llm_evaluator_pass_response=EvaluatorResponse.FAITHFULNESS_FACTUAL.value,
            model=self.model,
            on_fail=OnFailAction.EXCEPTION
        )

        # Output용 동기/비동기 Guard 설정
        # (참고) Input에 대해서는 평가하지 않음
        self.guards["output"]["sync"] = Guard().use(hallucination_validator)
        self.guards["output"]["async"] = AsyncGuard().use(hallucination_validator)

        logger.info(f"[{self.get_policy_name()}] Guard 설정 완료: model={self.model}")
