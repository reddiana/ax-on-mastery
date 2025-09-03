"""
Base interface for guardrail strategies.
"""

from abc import ABC, abstractmethod
from typing import Union, List, Literal

from genai_core.guardrails.models.validation_output import ValidationOutput

class GuardrailStrategy(ABC):
    """Base guardrail strategy interface that all strategies must implement."""

    @classmethod
    @abstractmethod
    def get_strategy_name(cls) -> str:
        """Return the name of the strategy."""
        pass

    @classmethod
    @abstractmethod
    def get_strategy_display_name(cls, locale: str = "ko") -> str:
        """Return the display name of the strategy."""
        pass

    @classmethod
    @abstractmethod
    def get_strategy_description(cls, locale: str = "ko") -> str:
        """Return the description of the strategy."""
        pass

    @classmethod
    @abstractmethod
    def get_priority(cls) -> int:
        """Return the display priority of the strategy (lower number = higher priority)."""
        pass

    @abstractmethod
    def validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'input', **kwargs) -> ValidationOutput:
        """
        Validate the given text against the guardrail strategy.
        :param text: Input or response text to validate.
        :return:  Validation result as a ValidationOutcome.
            - TODO: Implement a more complex return type if needed, such as a result object with details.
        """
        pass
