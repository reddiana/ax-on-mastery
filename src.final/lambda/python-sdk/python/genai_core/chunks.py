import os
import re
from typing import Optional, List
import uuid
import boto3
import genai_core.documents
import genai_core.embeddings
import genai_core.aurora.chunks
import genai_core.opensearch.chunks
from genai_core.types import CommonError, Task
from typing import List, Optional
from langchain_core.embeddings import Embeddings
from langchain_aws import BedrockEmbeddings
from langchain_experimental.text_splitter import SemanticChunker, BreakpointThresholdType
from langchain_text_splitters import RecursiveCharacterTextSplitter

PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME", "")
# (2025-05-25) KSH: 커스텀 로더 사용 시 청크 증강 여부를 환경 변수로 설정 (기본값: false)
AUGMENT_CHUNKS = os.environ.get("AUGMENT_CHUNKS", "false").lower() == "true"
s3 = boto3.resource("s3")


def add_chunks(
    replace: bool,
    workspace: dict,
    document: dict,
    document_sub_id: Optional[str],
    chunks: List[str],
    chunk_complements: List[str],
    path: Optional[str] = None,
):
    workspace_id = workspace["workspace_id"]
    engine = workspace["engine"]
    embeddings_model_provider = workspace["embeddings_model_provider"]
    embeddings_model_name = workspace["embeddings_model_name"]
    document_id = document["document_id"]
    document_type = document["document_type"]
    document_sub_type = document["document_sub_type"]
    path = path if path else document["path"]
    title = document["title"]

    embeddings_model = genai_core.embeddings.get_embeddings_model(
        embeddings_model_provider, embeddings_model_name
    )

    if embeddings_model is None:
        raise CommonError("Embeddings model not found")

    chunk_embeddings = genai_core.embeddings.generate_embeddings(
        embeddings_model, chunks, Task.STORE.value
    )
    chunk_ids = [uuid.uuid4() for _ in chunks]

    store_chunks_on_s3(workspace_id, document_id, document_sub_id, chunk_ids, chunks)

    if engine == "aurora":
        result = genai_core.aurora.chunks.add_chunks_aurora(
            workspace_id=workspace_id,
            document_id=document_id,
            document_sub_id=document_sub_id,
            document_type=document_type,
            document_sub_type=document_sub_type,
            path=path,
            title=title,
            chunk_ids=chunk_ids,
            chunk_embeddings=chunk_embeddings,
            chunks=chunks,
            chunk_complements=chunk_complements,
            replace=replace,
        )
    elif engine == "opensearch":
        result = genai_core.opensearch.chunks.add_chunks_open_search(
            workspace_id=workspace_id,
            document_id=document_id,
            document_sub_id=document_sub_id,
            document_type=document_type,
            document_sub_type=document_sub_type,
            path=path,
            title=title,
            chunk_ids=chunk_ids,
            chunk_embeddings=chunk_embeddings,
            chunks=chunks,
            chunk_complements=chunk_complements,
            replace=replace,
        )
    else:
        raise CommonError("Engine not supported")

    added_vectors = result["added_vectors"]
    genai_core.documents.set_document_vectors(
        workspace_id, document_id, added_vectors, replace=replace
    )

class SemanticChunkerBedrockEmbeddings:
    def __init__(self, model: str = "amazon.titan-embed-text-v2:0"):
        super().__init__()
        self.model = model
        self.bedrock_client = genai_core.clients.get_bedrock_client()
        self.bedrock_embeddings = BedrockEmbeddings(
            client=self.bedrock_client,
            model_id=model
        )

# (2025-06-07) KSH: LangChain의 SemanticChunker를 상속받아 최대 청크 길이를 설정할 수 있는 커스텀 시맨틱 청크 분할기
# 현재는 단순한 Stop Words 기반의 문장 분할을 사용하고 있으며, 필요에 따라 더 정교한 문장 분할 로직을 추가할 수 있음.

# (2025-06-07) KSH: 문장 분할을 위한 정규 표현식
SENTENCE_SPLITTER_REGEX = r"(?<=[.?!])\s+"

class SemanticChunkerWithMaxChunkLength(SemanticChunker):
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
        # chunk_overlap을 max_chunk_length의 10%로 설정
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
        # Splitting the chunk into sentences
        # (2025-06-13) KSH: 문장 분할을 위해 정규 표현식을 사용하여 청크를 문장 단위로 분할
        # sentences = re.split(SENTENCE_SPLITTER_REGEX, chunk)
        # new_chunks = []
        # current_chunk = []

        # # Check no sentence is longer than the max_chunk_length
        # longer_sentence_length = max(len(sentence) for sentence in sentences)
        # if longer_sentence_length > self.max_chunk_length:
        #     raise ValueError(
        #         f"Got a sentence longer than `max_chunk_length`: {longer_sentence_length}"
        #     )

        # for sentence in sentences:
        #     # Check if adding the next sentence exceeds the max_chunk_length
        #     if len(' '.join(current_chunk + [sentence])) <= self.max_chunk_length:
        #         current_chunk.append(sentence)
        #     else:
        #         # If current_chunk is not empty, save it as a new chunk
        #         if current_chunk:
        #             new_chunks.append(' '.join(current_chunk))
        #         # Start a new chunk with the current sentence
        #         current_chunk = [sentence]

        # # Add the last chunk if it exists
        # if current_chunk:
        #     new_chunks.append(' '.join(current_chunk))

        # return new_chunks

        # (2025-06-13) KSH: 문장 분할을 위해 LangChain의 RecursiveCharacterTextSplitter를 사용하여 청크를 문장 단위로 분할
        # RecursiveCharacterTextSplitter 초기화
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.max_chunk_length,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]  # 기본 구분자 사용
        )

        # 재귀 분할 수행
        sub_chunks = text_splitter.split_text(chunk)
        return sub_chunks

def split_content(workspace: dict, document: dict, content: str):
    chunking_strategy = workspace["chunking_strategy"]
    chunk_size = workspace["chunk_size"]
    chunk_overlap = workspace["chunk_overlap"]
    use_custom_loaders = workspace.get("use_custom_loaders", False)  # custom loader 옵션 확인

    if chunking_strategy == "recursive":
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len
        )
    # (2025-06-02) KSH: Semantic Chunker 추가
    elif chunking_strategy == "semantic":
        breakpoint_threshold_amount = float(workspace.get("breakpoint_threshold_amount", 93.0))
        print(f"Using Semantic Chunker with breakpoint threshold amount: {breakpoint_threshold_amount}")
        langchain_bedrock_embeddings = SemanticChunkerBedrockEmbeddings()
        text_splitter = SemanticChunkerWithMaxChunkLength(
            embeddings=langchain_bedrock_embeddings.bedrock_embeddings,
            breakpoint_threshold_amount=breakpoint_threshold_amount,
            # (2025-06-14) KSH: UI로부터 설정된 최대 청크 길이 설정
            max_chunk_length=chunk_size,
            chunk_overlap=chunk_overlap
        )
    else:
        raise CommonError(f"Chunking strategy not supported: {chunking_strategy}")

    text_data = text_splitter.split_text(content)
    text_data = [text.replace("\x00", "\uFFFD") for text in text_data]

    # custom loader가 활성화된 경우에만 chunk augmentation 적용
    if use_custom_loaders and AUGMENT_CHUNKS:
        augmented_chunks = [
            augment_chunk(chunk, document)
            for index, chunk in enumerate(text_data)
        ]
        return augmented_chunks

    return text_data

def store_chunks_on_s3(
    workspace_id: str,
    document_id: str,
    document_sub_id: Optional[str],
    chunk_ids: List[str],
    chunks: List[str],
):
    for chunk_id, chunk in zip(chunk_ids, chunks):
        path = f"{workspace_id}/{document_id}/chunks/{chunk_id}.txt"
        if document_sub_id:
            path = (
                f"{workspace_id}/{document_id}/{document_sub_id}/chunks/{chunk_id}.txt"
            )

        s3.Object(PROCESSING_BUCKET_NAME, path).put(Body=chunk)

# DAY4_LAB2 메타데이터 활용 강의에서 청크 증강 실습으로 사용하는 코드
def augment_chunk(
    chunk: str,
    document: dict
) -> str:
    metadata = {
        # 아래 부분을 추가하여 메타데이터 활용 강의에서 청크 증강 실습으로 사용하는 코드
        "filename": document.get("title", "")
        # "created_at": document.get("created_at", "")
    }

    # 메타데이터 텍스트 생성
    metadata_text = " | ".join([f"{k}: {v}" for k, v in metadata.items() if v])

    # 청크 증강
    return f"{metadata_text}\n\n{chunk}"
