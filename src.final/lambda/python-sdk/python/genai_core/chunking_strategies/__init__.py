"""
Chunking strategies for document processing.

This package contains different strategies for splitting documents into chunks.
"""

from genai_core.chunking_strategies.recursive import RecursiveChunkingStrategy
from genai_core.chunking_strategies.semantic import SemanticChunkingStrategy

__all__ = ["RecursiveChunkingStrategy", "SemanticChunkingStrategy"]
