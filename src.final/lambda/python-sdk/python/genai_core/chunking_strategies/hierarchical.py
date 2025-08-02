"""
계층적 청킹 전략 구현
계층적 청킹은 정보를 자식과 부모 청크의 중첩 구조로 구성하는 것을 포함합니다. 데이터 소스를 생성할 때, 부모 청크 크기, 자식 청크 크기, 그리고 각 청크 간의 중첩되는 토큰 수를 정의할 수 있습니다. 검색 과정에서 시스템은 처음에 자식 청크들을 검색하지만, 모델에 더 포괄적인 문맥을 제공하기 위해 이를 더 넓은 부모 청크로 대체합니다.
작은 텍스트 임베딩이 더 정확하지만, 검색은 포괄적인 문맥을 목표로 합니다. 계층적 청킹 시스템은 적절한 때에 검색된 자식 청크들을 해당 부모 청크로 대체함으로써 이러한 요구사항들의 균형을 맞춥니다.
계층적 청킹을 위해, Amazon Bedrock 지식 베이스는 다음과 같은 두 단계 또는 깊이의 청킹을 지정할 수 있도록 지원합니다:

부모: 최대 부모 청크 크기 및 중첩 크기를 설정합니다.
자식: 최대 자식 청크 크기 및 중첩 크기를 설정합니다.

참조: https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html#kb-hiearchical-chunking

---

Hierarchical chunking strategy implementation.
Hierarchical chunking involves organizing information into nested structures of child and parent chunks. When creating a data source, you are able to define the parent chunk size, child chunk size and the number of tokens overlapping between each chunk. During retrieval, the system initially retrieves child chunks, but replaces them with broader parent chunks so as to provide the model with more comprehensive context.
Small text embeddings are more precise, but retrieval aims for comprehensive context. A hierarchical chunking system balances these needs by replacing retrieved child chunks with their parent chunks when appropriate.
For hierarchical chunking, Amazon Bedrock knowledge bases supports specifying two levels or the following depth for chunking:

Parent: You set the maximum parent chunk size.
Child: You set the maximum child chunk size.

See https://docs.aws.amazon.com/bedrock/latest/userguide/kb-chunking.html#kb-hiearchical-chunking
"""
import uuid
from typing import List, Dict, Any

from langchain_text_splitters import RecursiveCharacterTextSplitter

from .base import ChunkingStrategy


class HierarchicalChunkingStrategy(ChunkingStrategy):
    """
    Implements hierarchical (parent-child) chunking strategy.
    """

    @classmethod
    def get_strategy_name(cls) -> str:
        return "hierarchical"

    @classmethod
    def get_strategy_display_name(cls, locale: str = "ko") -> str:
        """
        TODO: Implement localization support for strategy display names.
        Return the display name of the strategy based on locale.
        """
        return "계층적 청킹" if locale == "ko" else "Hierarchical Chunking"

    @classmethod
    def get_strategy_description(cls, locale: str = "ko") -> str:
        return (
            "계층적 청킹 전략은 정보를 부모와 자식 청크의 중첩 구조로 구성함으로써, 검색 질의에 대해 보다 관련있는 정보가 검색되도록 하면서 동시에 좀 더 포괄적인 문맥을 모델에 제공할 수 있도록 합니다."
            if locale == "ko"
            else "Hierarchical chunking strategy organizes information into a nested structure of parent and child chunks, enabling more relevant information retrieval for search queries while providing broader context to the model."
        )


    @classmethod
    def get_parameters_spec(cls, locale: str = "ko") -> list:
        """
        Return the specification of parameters that this strategy accepts.

        Returns:
            List of parameter specifications, each containing:
            - name: Parameter name
            - display_name: Display name of the parameter (localized)
            - type: Parameter type (int)
            - description: Parameter description (localized)
            - required: Whether the parameter is required
            - show: Whether to show this parameter in the UI
            - default: Default value (if any). (Note) Set as string regardless of type for consistency.
            - min: Minimum value (for numeric types)
            - max: Maximum value (for numeric types)
        """
        return [
            {
                "name": "parent_chunk_size",
                "display_name": "부모 청크 크기" if locale == "ko" else "Parent Chunk Size",
                "type": "int",
                "description": "각 부모 청크의 최대 크기입니다." if locale == "ko" else "Maximum size of each parent chunk",
                "required": True,
                "show": True,
                "default": "4000",
                "min": 400,
                "max": 20000
            },
            {
                "name": "parent_chunk_overlap",
                "display_name": "부모 청크 중첩 크기" if locale == "ko" else "Parent Chunk Overlap Size",
                "type": "int",
                "description": "부모 청크 간의 중첩 크기입니다" if locale == "ko" else "Overlap between parent chunks",
                "required": True,
                "show": True,
                "default": "400",
                "min": 0,
                "max": 4000
            },
            {
                "name": "child_chunk_size",
                "display_name": "자식 청크 크기" if locale == "ko" else "Child Chunk Size",
                "type": "int",
                "description": "각 자식 청크의 최대 크기입니다." if locale == "ko" else "Maximum size of each child chunk",
                "required": True,
                "show": True,
                "default": "1000",
                "min": 100,
                "max": 4000
            },
            {
                "name": "child_chunk_overlap",
                "display_name": "자식 청크 중첩 크기" if locale == "ko" else "Child Chunk Overlap Size",
                "type": "int",
                "description": "자식 청크 간의 중첩 크기입니다." if locale == "ko" else "Overlap between child chunks",
                "required": True,
                "show": True,
                "default": "100",
                "min": 0,
                "max": 1000
            }
        ]

    @staticmethod
    def split_text(content: str, **kwargs) -> List[str] | Dict[str, Any]:
        """
        Split text content using hierarchical chunking strategy.

        Args:
            content: The text content to split
            **kwargs: May include:
                workspace: The workspace to use for chunking

        Derived parameters (from workspace):
            parent_chunk_size: Maximum size of each parent chunk
            parent_chunk_overlap: Overlap between parent chunks
            child_chunk_size: Maximum size of each child chunk
            child_chunk_overlap: Overlap between child chunks

        Returns:
            Dictionary of text chunks organized into parent-child structure.

            {
                "parent_chunks": List of parent chunks with IDs,
                "child_chunks_by_parent": Dictionary mapping parent IDs to lists of child chunks,
                "child_to_parent_map": Dictionary mapping child IDs to parent IDs
            }

            Example structure:
            {
                "parent_chunks": [
                    {"id": "parent1", "text": "Parent chunk text 1"},
                    {"id": "parent2", "text": "Parent chunk text 2"}
                ],
                "child_chunks_by_parent": {
                    "parent1": [
                        {"id": "child1", "text": "Child chunk text 1"},
                        {"id": "child2", "text": "Child chunk text 2"}
                    ],
                    "parent2": [
                        {"id": "child3", "text": "Child chunk text 3"},
                        {"id": "child4", "text": "Child chunk text 4"}
                    ]
                },
                "child_to_parent_map": {
                    "child1": "parent1",
                    "child2": "parent1",
                    "child3": "parent2",
                    "child4": "parent2"
                }
            }

        Raises:
            ValueError: If workspace is not provided.
        """

        workspace = kwargs.get("workspace", {})
        if workspace is None:
            raise ValueError("Workspace must be provided for hierarchical chunking strategy.")

        parent_chunk_size = workspace.get('parent_chunk_size', 4000)
        parent_chunk_overlap = workspace.get('parent_chunk_overlap', 400)
        child_chunk_size = workspace.get('child_chunk_size', 1000)
        child_chunk_overlap = workspace.get('child_chunk_overlap', 100)
        separators = workspace.get('separators', ["\n\n", "\n", ".", " ", ""])

        # Step 1: Create parent chunks
        parent_splitter = RecursiveCharacterTextSplitter(
            chunk_size=parent_chunk_size,
            chunk_overlap=parent_chunk_overlap,
            separators=separators,
            length_function=len,
        )

        parent_chunks = parent_splitter.split_text(content)
        parent_chunks = [text.replace("\x00", "\uFFFD") for text in parent_chunks]

        # Step 2: Create child chunks for each parent chunk
        child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=child_chunk_size,
            chunk_overlap=child_chunk_overlap,
            separators=separators,
            length_function=len,
        )

        # Create structure to hold parent-child relationships
        parent_ids = [str(uuid.uuid4()) for _ in parent_chunks]
        parent_chunks_with_ids = [{"id": pid, "text": text} for pid, text in zip(parent_ids, parent_chunks)]

        # Maps parent IDs to lists of child chunks
        child_chunks_by_parent = {}
        # Maps child IDs to parent IDs
        child_to_parent_map = {}
        for parent in parent_chunks_with_ids:
            parent_id = parent["id"]
            parent_text = parent["text"]

            # Create child chunks for this parent
            children = child_splitter.split_text(parent_text)
            children = [text.replace("\x00", "\uFFFD") for text in children]

            # Generate IDs for each child chunk
            child_ids = [str(uuid.uuid4()) for _ in children]
            child_chunks_with_ids = [{"id": cid, "text": text} for cid, text in zip(child_ids, children)]

            # Store child chunks with reference to parent
            child_chunks_by_parent[parent_id] = child_chunks_with_ids

            # Create mapping from child ID to parent ID
            for child in child_chunks_with_ids:
                child_to_parent_map[child["id"]] = parent_id

        return {
            "parent_chunks": parent_chunks_with_ids,
            "child_chunks_by_parent": child_chunks_by_parent,
            "child_to_parent_map": child_to_parent_map
        }
