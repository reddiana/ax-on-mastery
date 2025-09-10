"""
Denied Topic Policy implementation.
"""
import logging
from typing import List
from guardrails.types import OnFailAction
from guardrails import Guard, AsyncGuard
from .policy import Policy
from genai_core.guardrails.guardrail_policies.validators.denied_topics import DeniedTopics

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class DeniedTopicPolicy(Policy):
    """
    3. Denied Topic Policy
    A policy that checks for denied topics in the text.
    This policy denies any text that contains specific topics such as politics or religion.
    For example, if the text contains words like "politics" or "religion",
    it will be considered inappropriate and will not pass the policy check.
    """
    def __init__(self,
                 valid_topics: List[str] = None,
                 invalid_topics: List[str] = None,
                 model: str = "anthropic.claude-3-5-haiku-20241022-v1:0",
                 **kwargs):
        self.valid_topics = valid_topics or []
        self.invalid_topics = invalid_topics or []
        self.model = model
        super().__init__(**kwargs)

    def _setup_guard(self):
        denied_topics_validator = DeniedTopics(
            valid_topics=self.valid_topics,
            invalid_topics=self.invalid_topics,
            model=self.model,
            on_fail=OnFailAction.EXCEPTION
        )

        # Input용 Guard 설정
        self.guards["input"]["sync"] = Guard().use(denied_topics_validator)
        self.guards["input"]["async"] = AsyncGuard().use(denied_topics_validator)

        # Output용 Guard 설정
        self.guards["output"]["sync"] = Guard().use(denied_topics_validator)
        self.guards["output"]["async"] = AsyncGuard().use(denied_topics_validator)

        logger.info(f"[{self.get_policy_name()}] Guard 설정 완료: valid_topics={self.valid_topics}, invalid_topics={self.invalid_topics}, model={self.model}")
