"""
Content Moderation Policy implementation.
"""
import logging

from .policy import Policy
from genai_core.guardrails.guardrail_policies.validators.content_moderation.content_moderation_constants import \
    CONTENT_MODERATION_DEFAULT_THRESHOLDS

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class ContentModerationPolicy(Policy):
    """
    1. Content Moderation Policy
    A policy that checks for inappropriate content such as profanity or violence.
    This policy denies any text that contains specific denied words or phrases.
    """
    def __init__(
            self,
            *,
            judge_model_id='anthropic.claude-3-haiku-20240307-v1:0',
            thresholds: dict[str, float] = None,
            **kwargs
    ):
        if thresholds is None:
            thresholds = CONTENT_MODERATION_DEFAULT_THRESHOLDS

        # Judge LLM 모델 ID가 전달되지 않는다면 기본 설정으로 super initializer에 전달.
        super().__init__(judge_model_id=judge_model_id, thresholds=thresholds, **kwargs)


    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.content_moderation import SemanticContentModerationValidator
        semantic_content_moderation_validator = SemanticContentModerationValidator(
            judge_model_id=self.judge_model_id,
            thresholds=self.thresholds,
        )

        # Input/Output 모두에 대해 검증기 사용
        self._setup_guards_for_all_sources(semantic_content_moderation_validator)

        logger.info(f"[{self.get_policy_name()}] Guard 설정 완료: judge_model_id={self.judge_model_id}, thresholds={self.thresholds}")
