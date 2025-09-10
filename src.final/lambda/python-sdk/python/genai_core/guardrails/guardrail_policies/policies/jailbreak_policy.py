"""
Jailbreak Policy implementation.
"""

from guardrails import Guard

from .policy import Policy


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
            bedrock_client=None,
            judge_model_id='anthropic.claude-3-haiku-20240307-v1:0',
    ):
        self.bedrock_client = None
        self.judge_model_id = None

        # superclass sets `self.bedrock_client` and `self.judge_model_id` for us
        super().__init__(
            bedrock_client=bedrock_client,
            judge_model_id=judge_model_id,
        )

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.jailbreak import JailbreakValidator
        # `self.bedrock_client` and `self.judge_model_id` have already been set by superclass
        self.guard = Guard().use(JailbreakValidator(
            bedrock_client=self.bedrock_client,
            judge_model_id=self.judge_model_id,
        ))
