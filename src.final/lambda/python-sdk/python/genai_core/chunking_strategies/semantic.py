"""
Semantic chunking strategy implementation.

(2025-06-07) KSH: LangChain의 SemanticChunker를 상속받아 최대 청크 길이를 설정할 수 있는 커스텀 시맨틱 청크 분할기
현재는 단순한 Stop Words 기반의 문장 분할을 사용하고 있으며, 필요에 따라 더 정교한 문장 분할 로직을 추가할 수 있음.
"""
import re
from typing import List, Optional
from langchain_core.embeddings import Embeddings
from langchain_aws import BedrockEmbeddings
from langchain_experimental.text_splitter import SemanticChunker, BreakpointThresholdType
from langchain_text_splitters import RecursiveCharacterTextSplitter
import genai_core.clients

# Sentence splitter regex for text processing
SENTENCE_SPLITTER_REGEX = r"(?<=[.?!])\s+"


class SemanticChunkerBedrockEmbeddings:
    """
    Wrapper for Bedrock embeddings to use with semantic chunker.
    """
    def __init__(self, model: str = "amazon.titan-embed-text-v2:0"):
        super().__init__()
        self.model = model
        self.bedrock_client = genai_core.clients.get_bedrock_client()
        self.bedrock_embeddings = BedrockEmbeddings(
            client=self.bedrock_client,
            model_id=model
        )


class SemanticChunkerWithMaxChunkLength(SemanticChunker):
    """
    Custom semantic chunker with maximum chunk length support.
    """
    def __init__(
            self,
            embeddings: Embeddings,
            add_start_index: bool = False,
            breakpoint_threshold_type: BreakpointThresholdType = "percentile",
            breakpoint_threshold_amount: Optional[float] = None,
            number_of_chunks: Optional[int] = None,
            max_chunk_length: Optional[int] = None,
            chunk_overlap: Optional[int] = None,
    ):
        super().__init__(
            embeddings=embeddings,
            add_start_index=add_start_index,
            breakpoint_threshold_type=breakpoint_threshold_type,
            breakpoint_threshold_amount=breakpoint_threshold_amount,
            number_of_chunks=number_of_chunks,
        )
        self.max_chunk_length = max_chunk_length if max_chunk_length else 1000
        # Set chunk_overlap to 10% of max_chunk_length if not provided
        self.chunk_overlap = chunk_overlap if chunk_overlap else int(self.max_chunk_length * 0.1)

    def split_text(
            self,
            text: str,
    ) -> List[str]:
        chunks = super().split_text(text)

        if not self.max_chunk_length:
            return chunks

        # Modify chunk creation with max_chunk_length check
        final_chunks = []
        for chunk in chunks:
            if len(chunk) > self.max_chunk_length:
                final_chunks.extend(self.split_chunk_by_length(chunk))
            else:
                final_chunks.append(chunk)

        return final_chunks

    def split_chunk_by_length(self, chunk: str) -> List[str]:
        # Use RecursiveCharacterTextSplitter for sub-chunking
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.max_chunk_length,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]  # Default separators
        )

        # Perform recursive splitting
        sub_chunks = text_splitter.split_text(chunk)
        return sub_chunks


class SemanticChunkingStrategy:
    """
    Implements semantic text splitting strategy.
    """
    
    @staticmethod
    def split_text(content: str, chunk_size: int, chunk_overlap: int, 
                  breakpoint_threshold_amount: float = 93.0) -> List[str]:
        """
        Split text content using semantic chunker.
        
        Args:
            content: The text content to split
            chunk_size: Maximum size of each chunk
            chunk_overlap: Overlap between chunks
            breakpoint_threshold_amount: Threshold for semantic breakpoints
            
        Returns:
            List of text chunks
        """
        print(f"Using Semantic Chunker with breakpoint threshold amount: {breakpoint_threshold_amount}")
        
        langchain_bedrock_embeddings = SemanticChunkerBedrockEmbeddings()
        text_splitter = SemanticChunkerWithMaxChunkLength(
            embeddings=langchain_bedrock_embeddings.bedrock_embeddings,
            breakpoint_threshold_amount=breakpoint_threshold_amount,
            max_chunk_length=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        text_data = text_splitter.split_text(content)
        # Replace null bytes with replacement character
        text_data = [text.replace("\x00", "\uFFFD") for text in text_data]
        
        return text_data
