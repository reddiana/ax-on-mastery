"""
Recursive chunking strategy implementation.
"""
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter


class RecursiveChunkingStrategy:
    """
    Implements recursive character text splitting strategy.
    """
    
    @staticmethod
    def split_text(content: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """
        Split text content using recursive character text splitter.
        
        Args:
            content: The text content to split
            chunk_size: Maximum size of each chunk
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of text chunks
        """
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len
        )
        
        text_data = text_splitter.split_text(content)
        # Replace null bytes with replacement character
        text_data = [text.replace("\x00", "\uFFFD") for text in text_data]
        
        return text_data
