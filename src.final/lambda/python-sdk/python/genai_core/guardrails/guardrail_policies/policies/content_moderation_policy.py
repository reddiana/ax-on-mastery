"""
Content Moderation Policy implementation.
"""

from guardrails import Guard

from .policy import Policy


class ContentModerationPolicy(Policy):
    """
    1. Content Moderation Policy
    A policy that checks for inappropriate content such as profanity or violence.
    This policy denies any text that contains specific denied words or phrases.
    """

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.content_moderation import ContentModerationValidator
        self.guard = Guard().use(ContentModerationValidator())
