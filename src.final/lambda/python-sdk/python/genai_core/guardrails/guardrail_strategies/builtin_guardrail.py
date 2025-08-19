"""
Policy based guardrail strategy.

(2025-08-18) KSH: 이 가드레일 전략은 Ahead-of-time, Predefined, Built-in 가드레일 정책에 따라 가드레일을 구현한다.
- 가드레일 정책 구현 위치: ../guardrail_policies/guardrail_builtin_policies.py
"""
from typing import List

from genai_core.guardrails.guardrail_policies.builtin_policies import Policy

from .base import GuardrailStrategy


class BuiltinGuardrailStrategy(GuardrailStrategy):
    """
    Implements a guardrail strategy that combines multiple builtin policies to validate input text.
    """
    def __init__(self, policies: List[Policy]):
        self.policies = policies

    @classmethod
    def get_strategy_name(cls) -> str:
        """Get the name of the strategy."""
        return "builtin"

    @classmethod
    def get_strategy_display_name(cls, locale: str = "ko") -> str:
        """Get the display name of the strategy based on locale."""
        return "빌트인 가드레일" if locale == "ko" else "Built-in Guardrail"

    @classmethod
    def get_strategy_description(cls, locale: str = "ko") -> str:
        """Get the description of the strategy based on locale."""
        return (
            "여러 빌트인 정책을 조합하여 입력 텍스트 혹은 응답을 검증합니다." if locale == "ko"
            else "Combines multiple built-in policies to validate input or response text."
        )

    @classmethod
    def get_priority(cls) -> int:
        """Get the display priority of the strategy (lower number = higher priority, 1-based)."""
        return 1

    def validate(self, text: str) -> bool:
        for policy in self.policies:
            if not policy.check(text):
                return False
        return True
