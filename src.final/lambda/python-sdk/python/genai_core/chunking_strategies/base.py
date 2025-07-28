"""
Base interface for chunking strategies.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional


class ChunkingStrategy(ABC):
    """Base chunking strategy interface that all strategies must implement."""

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
    def get_parameters_spec(cls, locale: str = "ko") -> List[Dict[str, Any]]:
        """
        Return the specification of parameters that this strategy accepts.

        Returns:
            List of parameter specifications, each containing:
            - name: Parameter name
            - type: Parameter type (int, float, string, boolean)
            - description: Parameter description
            - required: Whether the parameter is required
            - default: Default value (if any)
            - min: Minimum value (for numeric types)
            - max: Maximum value (for numeric types)
        """
        pass

    @staticmethod
    @abstractmethod
    def split_text(content: str, **kwargs) -> List[str] | Dict[str, Any]:
        """
        Split text content using this chunking strategy.

        Args:
            content: The text content to split
            **kwargs: Strategy-specific parameters

        Returns:
            List of text chunks
        """
        pass
