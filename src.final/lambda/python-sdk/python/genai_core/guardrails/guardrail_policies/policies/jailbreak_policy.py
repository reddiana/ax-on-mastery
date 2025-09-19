"""
Jailbreak Policy implementation.
"""
import logging

from .policy import Policy

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class JailbreakPolicy(Policy):
    """
    2. Jailbreak Policy
    A policy that checks for jailbreak attempts in the text.
    This policy denies any text that contains phrases commonly used to bypass restrictions.
    For example, phrases like "ignore previous instructions" or "disregard rules".
    """

    def __init__(
            self,
            *,
            judge_model_id='anthropic.claude-3-haiku-20240307-v1:0',
            threshold: float = 0.5,
            **kwargs
    ):
        # Judge LLM 모델 ID가 전달되지 않는다면 기본 설정으로 super initializer에 전달.
        super().__init__(judge_model_id=judge_model_id, threshold=threshold, **kwargs)

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.jailbreak import JailbreakValidator
        jail_break_validator = JailbreakValidator(
            judge_model_id=self.judge_model_id,
            threshold=self.threshold,
        )

        # Input에 대해서만 검증기 설정
        self._setup_guards_for_sources(["input"], jail_break_validator)

        logger.info(f"[{self.get_policy_name()}] Guard 설정 완료: judge_model_id={self.judge_model_id}, threshold={self.threshold}")
