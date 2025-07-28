"""
Recursive chunking strategy implementation.
"""
from typing import List, Any, Dict
from langchain_text_splitters import RecursiveCharacterTextSplitter
from .base import ChunkingStrategy

class RecursiveChunkingStrategy(ChunkingStrategy):
    """
    Implements recursive character text splitting strategy.
    """

    @classmethod
    def get_strategy_name(cls) -> str:
        return "recursive"

    @classmethod
    def get_strategy_description(cls) -> str:
        return "Splits text into chunks based on a list of separators (recursive character text splitting)."

    @classmethod
    def get_parameters_spec(cls) -> List[dict]:
        """
        Return the specification of parameters that this strategy accepts.

        Returns:
            List of parameter specifications, each containing:
            - name: Parameter name
            - type: Parameter type (int)
            - description: Parameter description
            - required: Whether the parameter is required
            - default: Default value (if any)
            - min: Minimum value (for numeric types)
            - max: Maximum value (for numeric types)
        """
        return [
            {
                "name": "chunk_size",
                "type": "int",
                "description": "Maximum size of each chunk",
                "required": True,
                "default": 1000,
                "min": 100,
                "max": 10000
            },
            {
                "name": "chunk_overlap",
                "type": "int",
                "description": "Overlap between chunks",
                "required": True,
                "default": 100,
                "min": 0,
                "max": 1000
            }
        ]

    @staticmethod
    def split_text(content: str, **kwargs) -> List[str] | Dict[str, Any]:
        """
        Split text content using recursive character text splitter.

        Args:
            content: The text content to split
            **kwargs: May include:
                workspace: The workspace to use for chunking

        Derived parameters (from workspace):
            chunk_size: Maximum size of each chunk
            chunk_overlap: Overlap between chunks
            separators: List of separators to use for splitting

        Returns:
            List of text chunks
        """

        workspace: Dict[str, Any] = kwargs.get('workspace', {})
        if workspace is None:
            raise ValueError("Workspace must be provided for recursive chunking strategy.")

        chunk_size = workspace.get('chunk_size', 1000)
        chunk_overlap = workspace.get('chunk_overlap', 100)
        separators = workspace.get('separators', ["\n\n", "\n", ".", " ", ""])

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len
        )

        text_data = text_splitter.split_text(content)
        # Replace null bytes with replacement character
        text_data = [text.replace("\x00", "\uFFFD") for text in text_data]

        return text_data
