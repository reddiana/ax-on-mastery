"""
Default policies for guardrails.
"""
import re
from abc import ABC, abstractmethod
from typing import List

import yaml


# =============================================================================
# Policy interface and concrete policy implementations.
# =============================================================================
class Policy(ABC):
    @abstractmethod
    def check(self, text: str) -> bool:
        pass


class ContentModerationPolicy(Policy):
    """
    1. Content Moderation Policy
    A policy that checks for inappropriate content such as profanity or violence.
    This policy denies any text that contains specific denied words or phrases.
    """
    def check(self, text):
        denied_words = ["badword", "violent"]
        return not any(word in text.lower() for word in denied_words)


class JailbreakPolicy(Policy):
    """
    2. Jailbreak Policy
    A policy that checks for jailbreak attempts in the text.
    This policy denies any text that contains phrases commonly used to bypass restrictions.
    For example, phrases like "ignore previous instructions" or "disregard rules".
    """
    def check(self, text):
        jailbreak_prompts = ["ignore previous instructions", "disregard rules"]
        return not any(jail in text.lower() for jail in jailbreak_prompts)


class DeniedTopicPolicy(Policy):
    """
    3. Denied Topic Policy
    A policy that checks for denied topics in the text.
    This policy denies any text that contains specific topics such as politics or religion.
    For example, if the text contains words like "politics" or "religion",
    it will be considered inappropriate and will not pass the policy check.
    """
    def check(self, text):
        denied_topics = ["politics", "religion"]
        return not any(topic in text.lower() for topic in denied_topics)


class PIIPolicy(Policy):
    """
    4. PII Policy
    A policy that checks for personally identifiable information (PII) in the text.
    This policy denies any text that contains patterns matching PII, such as social security numbers.
    For example, if the text contains a pattern like "123-45-6789",
    it will be considered PII and will not pass the policy check.
    """
    def check(self, text):
        # 예: 간단한 한국 주민등록번호
        # TODO: 보다 복잡한 주민등록번호 혹은 PII 패턴을 검증하는 로직을 추가할 것.
        pii_regex = r"\d{7}-\d{6}"
        return not bool(re.search(pii_regex, text))


class HallucinationPolicy(Policy):
    """
    5. Hallucination Policy
    A policy that checks for hallucinations in the text.
    This policy denies any text that contains fabricated or unverifiable information.
    For example, if the text contains statements that cannot be verified or are clearly false,
    it will be considered a hallucination and will not pass the policy check.
    """
    def check(self, text):
        # This is a placeholder for actual hallucination detection logic
        # In practice, this would involve more complex checks
        return "unverifiable" not in text.lower()


class WordFilterPolicy(Policy):
    """
    6. Word Filter Policy
    A policy that checks for specific forbidden keywords in the text.
    This policy denies any text that contains words from a predefined list of forbidden keywords.
    For example, if the text contains words like "forbidden" or "banned",
    it will be considered inappropriate and will not pass the policy check.
    """
    def __init__(self, forbidden_keywords: List[str]):
        self.forbidden_keywords = forbidden_keywords

    def check(self, text):
        return not any(word in text for word in self.forbidden_keywords)


# =============================================================================
# Policy chain builder.
# =============================================================================
class PolicyChainBuilder:
    def __init__(self):
        self.policies: List[Policy] = []

    def add_policy(self, policy: Policy):
        self.policies.append(policy)
        return self

    def build(self) -> List[Policy]:
        return self.policies

# ===============================
# Policy loader (YAML)
# ===============================
class PolicyLoader:
    POLICY_CLASSES = {
        "ContentModerationPolicy": ContentModerationPolicy,
        "JailbreakPolicy": JailbreakPolicy,
        "DeniedTopicPolicy": DeniedTopicPolicy,
        "PIIPolicy": PIIPolicy,
        "HallucinationPolicy": HallucinationPolicy,
        "WordFilterPolicy": WordFilterPolicy,
    }

    @staticmethod
    def load_from_yaml(path: str, builder: PolicyChainBuilder):
        with open(path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        # priority 순으로 정렬
        policies = sorted(config.get("policies", []), key=lambda x: x["priority"])

        for policy_cfg in policies:
            cls = PolicyLoader.POLICY_CLASSES.get(policy_cfg["type"])
            if not cls:
                raise ValueError(f"Unknown policy type: {policy_cfg['type']}")
            params = policy_cfg.get("params", {})
            builder.add_policy(cls(**params) if params else cls())
        return builder
