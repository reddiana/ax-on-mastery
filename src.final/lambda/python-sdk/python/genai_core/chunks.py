import os
# import uuid
from typing import Optional, List, Dict, Any, Type

# import boto3

# import genai_core.documents
# import genai_core.embeddings
# import genai_core.opensearch.chunks
# import genai_core.aurora.chunks
from genai_core.chunking_strategies import ChunkingStrategyRegistry
# from genai_core.types import CommonError, Task
from genai_core.chunking_strategies.base import ChunkingStrategy

# PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME", "")
# (2025-05-25) KSH: 커스텀 로더 사용 시 청크 증강 여부를 환경 변수로 설정 (기본값: false)
AUGMENT_CHUNKS = os.environ.get("AUGMENT_CHUNKS", "false").lower() == "true"
# s3 = boto3.resource("s3")


def list_chunking_strategies() -> list[dict]:
    """
    List all available chunking strategies with their metadata.

    returns:
        List of dictionaries, each containing information about a chunking strategy:
    """

    all_chunking_registries: Dict[str, Type[ChunkingStrategy]] = ChunkingStrategyRegistry.get_all_strategies()

    chunking_strategies = []
    for strategy_name, cls in all_chunking_registries.items():
        if not issubclass(cls, ChunkingStrategy):
            continue
        chunking_strategies.append(
            {
                "name": cls.get_strategy_name(),
                "display_name": cls.get_strategy_display_name(),
                "description": cls.get_strategy_description(),
                "priority": cls.get_priority(),
                "parameters": cls.get_parameters_spec(),
            }
        )

    # Sort strategies by priority (lower number = higher priority)
    chunking_strategies.sort(key=lambda x: x["priority"])
    return chunking_strategies


def store_chunks(
    replace: bool,
    workspace: dict,
    document: dict,
    document_sub_id: Optional[str],
    chunks: List[str] | Dict[str, Any],
    chunk_complements: List[str],
    path: Optional[str] = None,
):
    """
    Store chunks in the vector database and S3 based on the workspace's chunking strategy.
    (2025-07-27) KSH: Applied hierarchical chunking strategy reorganization to support parent-child relationships
    TODO:
        - (YAGNI) As of now, the most simple modification adopted to add chunks for the hierarchical chunking strategy.
        - In the future, we may need to implement a more sophisticated logic to index parent-child relationships.
    """
    chunking_strategy = workspace.get("chunking_strategy", "recursive")
    (strategy := ChunkingStrategyRegistry.get_strategy(chunking_strategy)) and \
        strategy.store_chunks(replace, workspace, document, document_sub_id, chunks, chunk_complements, path)

    # workspace_id = workspace["workspace_id"]
    # engine = workspace["engine"]
    # embeddings_model_provider = workspace["embeddings_model_provider"]
    # embeddings_model_name = workspace["embeddings_model_name"]
    # document_id = document["document_id"]
    # document_type = document["document_type"]
    # document_sub_type = document["document_sub_type"]
    # path = path if path else document["path"]
    # title = document["title"]
    # chunking_strategy = workspace["chunking_strategy"]
    #
    # embeddings_model = genai_core.embeddings.get_embeddings_model(
    #     embeddings_model_provider, embeddings_model_name
    # )
    #
    # if embeddings_model is None:
    #     raise CommonError("Embeddings model not found")
    #
    # # (2025-07-27) KSH: Chunks as list incoming from conventional chunking strategies, for example, "recursive" or "semantic".
    # # TODO: Consider more sophisticated chunking strategies check maybe with additional metadata.
    # if isinstance(chunks, list):
    #     chunk_embeddings = genai_core.embeddings.generate_embeddings(
    #         embeddings_model, chunks, Task.STORE.value
    #     )
    #     chunk_ids = [uuid.uuid4() for _ in chunks]
    #
    #     store_chunks_on_s3(workspace_id, document_id, document_sub_id, chunk_ids, chunks)
    #
    #     if engine == "aurora":
    #         result = genai_core.aurora.chunks.add_chunks_aurora(
    #             workspace_id=workspace_id,
    #             document_id=document_id,
    #             document_sub_id=document_sub_id,
    #             document_type=document_type,
    #             document_sub_type=document_sub_type,
    #             path=path,
    #             title=title,
    #             chunk_ids=chunk_ids,
    #             chunk_embeddings=chunk_embeddings,
    #             chunks=chunks,
    #             chunk_complements=chunk_complements,
    #             replace=replace,
    #         )
    #     elif engine == "opensearch":
    #         result = genai_core.opensearch.chunks.add_chunks_open_search(
    #             workspace_id=workspace_id,
    #             document_id=document_id,
    #             document_sub_id=document_sub_id,
    #             document_type=document_type,
    #             document_sub_type=document_sub_type,
    #             path=path,
    #             title=title,
    #             chunk_ids=chunk_ids,
    #             chunk_embeddings=chunk_embeddings,
    #             chunks=chunks,
    #             chunk_complements=chunk_complements,
    #             replace=replace,
    #         )
    #     else:
    #         raise CommonError("Engine not supported")
    #
    #     added_vectors = result["added_vectors"]
    #     genai_core.documents.set_document_vectors(
    #         workspace_id, document_id, added_vectors, replace=replace
    #     )
    # elif chunking_strategy == "hierarchical" and isinstance(chunks, dict):
    #     # (2025-07-27) KSH: Chunks as dict incoming from hierarchical chunking strategy.
    #     # If the chunking strategy is hierarchical, chunks will be a dictionary with parent-child relationships.
    #     # See: genai_core.chunking_strategies.hierarchical.HierarchicalChunkingStrategy.split_text.
    #
    #     # Step 1: Store parent chunks on S3.
    #     # Acquire parent chunks and their IDs, with IDs are storead as follows:
    #     # {
    #     #     "parent_chunks": [
    #     #         {"id": "parent1", "text": "Parent chunk text 1"},
    #     #         {"id": "parent2", "text": "Parent chunk text 2"}
    #     #     ],
    #
    #     parent_chunks = chunks["parent_chunks"]
    #     # Add prefix "hierarchical/" to each parent chunk ID to hold S3 path prefix.
    #     parent_chunk_s3_prefix_ids, parent_chunk_ids, parent_chunk_texts = (
    #         zip(*[(f"hierarchical/{c['id']}", c['id'], c['text']) for c in parent_chunks]))
    #
    #     store_chunks_on_s3(workspace_id, document_id, document_sub_id, parent_chunk_s3_prefix_ids, parent_chunk_texts)
    #
    #     # Step 2: Store child chunks on S3.
    #     # Child chunks are as follows:
    #     # {
    #     #     "child_chunks_by_parent": {
    #     #         "parent1": [
    #     #             {"id": "child1", "text": "Child chunk text 1"},
    #     #             {"id": "child2", "text": "Child chunk text 2"}
    #     #         ],
    #     #         "parent2": [
    #     #             {"id": "child3", "text": "Child chunk text 3"},
    #     #             {"id": "child4", "text": "Child chunk text 4"}
    #     #         ]
    #     #     },
    #     # }
    #     child_chunks_by_parent = chunks["child_chunks_by_parent"]
    #     child_chunk_s3_prefix_ids = []
    #     child_chunk_ids = []
    #     child_chunk_texts = []
    #     for parent_id, child_chunks in child_chunks_by_parent.items():
    #         # Add prefix "child/" to each child chunk ID to hold S3 path prefix.
    #         child_chunk_s3_prefix_ids.extend([f"hierarchical/{parent_id}/{child_chunk['id']}" for child_chunk in child_chunks])
    #         child_chunk_ids.extend([child_chunk["id"] for child_chunk in child_chunks])
    #         child_chunk_texts.extend([child_chunk["text"] for child_chunk in child_chunks])
    #
    #     # 자식 청크 검증
    #     assert len(child_chunk_ids) == len(child_chunk_texts)  # ID와 텍스트 개수 일치
    #     assert all(isinstance(id, str) for id in child_chunk_ids)  # 모든 ID가 문자열
    #     assert all(isinstance(text, str) for text in child_chunk_texts)  # 모든 텍스트가 문자열
    #     assert all("hierarchical/" in id for id in child_chunk_ids)  # 모든 ID가 올바른 접두어 포함
    #
    #     # Step 3: Calculate embeddings for parent and child chunks to store their indices into the vector database.
    #     parent_chunk_embeddings = genai_core.embeddings.generate_embeddings(
    #         embeddings_model, parent_chunk_texts, Task.STORE.value
    #     )
    #     child_chunk_embeddings = genai_core.embeddings.generate_embeddings(
    #         embeddings_model, child_chunk_texts, Task.STORE.value
    #     )
    #
    #     if engine == "opensearch":
    #         # Add parent chunks to OpenSearch.
    #         parent_chunk_result = genai_core.opensearch.chunks.add_chunks_open_search(
    #             workspace_id=workspace_id,
    #             document_id=document_id,
    #             document_sub_id=document_sub_id,
    #             document_type=document_type,
    #             document_sub_type=document_sub_type,
    #             path=path,
    #             title=title,
    #             chunk_ids=parent_chunk_ids,
    #             chunk_embeddings=parent_chunk_embeddings,
    #             chunks=parent_chunk_texts,
    #             chunk_complements=chunk_complements,
    #             replace=replace,
    #         )
    #
    #         # Add child chunks to OpenSearch.
    #         child_chunk_result = genai_core.opensearch.chunks.add_chunks_open_search(
    #             workspace_id=workspace_id,
    #             document_id=document_id,
    #             document_sub_id=document_sub_id,
    #             document_type=document_type,
    #             document_sub_type=document_sub_type,
    #             path=path,
    #             title=title,
    #             chunk_ids=child_chunk_ids,
    #             chunk_embeddings=child_chunk_embeddings,
    #             chunks=child_chunk_texts,
    #             chunk_complements=chunk_complements,
    #             replace=replace,
    #             child_to_parent_map=chunks.get("child_to_parent_map", {})
    #         )
    #     else:
    #         raise CommonError(f"Engine [{engine}] not supported for hierarchical chunking")
    #
    #     genai_core.documents.set_document_vectors(
    #         workspace_id, document_id, parent_chunk_result["added_vectors"], replace=replace, attribute_name_to_update="parent_vectors"
    #     )
    #     genai_core.documents.set_document_vectors(
    #         workspace_id, document_id, child_chunk_result["added_vectors"], replace=replace, attribute_name_to_update="child_vectors"
    #     )
    #     added_vectors = parent_chunk_result["added_vectors"] + child_chunk_result["added_vectors"]
    #     genai_core.documents.set_document_vectors(
    #         workspace_id, document_id, added_vectors, replace=replace
    #     )


def split_content(workspace: dict, document: dict, content: str) -> List[str] | Dict[str, Any]:
    """
    Split the content into chunks based on the workspace's chunking strategy.

    (2025-07-27) KSH: Applied chunking strategy reorganization to support flexible chunking strategies.

    Args:
        workspace (dict): Workspace configuration containing chunking strategy and parameters.
        document (dict): Document metadata.
        content (str): The content to be split into chunks.
    """

    strategy_name = workspace["chunking_strategy"]
    use_custom_loaders = workspace.get("use_custom_loaders", False)  # custom loader 옵션 확인

    strategy_cls = ChunkingStrategyRegistry.get_strategy(strategy_name)

    # 청킹 전략 클래스에서 정의된 파라미터 스펙을 순회하며 워크스페이스에서 해당 값들을 추출
    # 파라미터 이름을 키로 하여 워크스페이스에서 값을 가져와 params 딕셔너리에 저장
    params: dict[str, Any] = {}
    for spec in strategy_cls.get_parameters_spec():
        params[spec['name']] = workspace[spec['name']]

    text_data = strategy_cls.split_text(content=content, **params)

    # Custom Loader가 활성화된 경우에만 chunk augmentation 적용
    # (2025-07-29) KSH 의견:
    # - 원 소스 코드 작성자인 LKH님께서는 메타데이터를 직접 청크 내용에 주입하는 방법을 택하심
    # - 하지만, 이는 청크의 내용을 변경하므로 가급적 별도의 메타데이터 필드를 활용하는 것이 좋다는 의견임
    # - TODO: 추후 메타데이터 필드를 활용한 청크 증강 방법으로 변경 필요
    if use_custom_loaders and AUGMENT_CHUNKS and isinstance(text_data, list):
        augmented_chunks = [
            augment_chunk(chunk, document)
            for index, chunk in enumerate(text_data)
        ]
        return augmented_chunks

    return text_data

# def store_chunks_on_s3(
#     workspace_id: str,
#     document_id: str,
#     document_sub_id: Optional[str],
#     chunk_ids: List[str],
#     chunks: List[str],
# ):
#     for chunk_id, chunk in zip(chunk_ids, chunks):
#         path = f"{workspace_id}/{document_id}/chunks/{chunk_id}.txt"
#         if document_sub_id:
#             path = (
#                 f"{workspace_id}/{document_id}/{document_sub_id}/chunks/{chunk_id}.txt"
#             )
#
#         s3.Object(PROCESSING_BUCKET_NAME, path).put(Body=chunk)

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
