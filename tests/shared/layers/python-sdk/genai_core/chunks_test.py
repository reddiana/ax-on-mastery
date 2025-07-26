import pytest
from unittest.mock import patch, MagicMock
from genai_core.chunks import split_content, list_chunking_strategies
from genai_core.types import CommonError


def test_split_content_recursive_strategy(mocker):
    chunk_size = 500
    chunk_overlap = 50              # Overlap 목표치
    chunk_overlap_test_target = 40  # Overlap 테스트 수치 (이 수치 만큼 겹치면 통과)

    # Mock workspace and document
    workspace = {
        "chunking_strategy": "recursive",
        "chunk_size": chunk_size,
        "chunk_overlap": chunk_overlap,
        "use_custom_loaders": False
    }
    document = {"document_id": "test-doc-id"}
    
    # Test content
    content = ""
    for i in range(100):
        content += f'{i+1}) This is a test content. '  # Create content long enough to be split
    
    # Call the function
    result = split_content(workspace, document, content)
    
    # Verify results
    assert isinstance(result, list)
    assert len(result) > 0
    # Check that chunks are not larger than chunk_size
    for chunk in result:
        assert len(chunk) <= workspace["chunk_size"]

    # Verify content

    result_length = len(result)
    assert result_length == 7  # 7개의 청크로 나뉘어 짐

    chunk_lengths = [len(result[i]) for i in range(result_length)]
    assert chunk_lengths == [498, 495, 495, 495, 495, 495, 100]

    # Verify properties

    for i in range(result_length):
        # 청크의 크기가 최대치 이하인 지 확인
        assert len(result[i]) <= chunk_size
        # 다음 청크의 앞 부분이 이전 청크에 있는 지 (Overlap이 발생 하는지) 확인
        if i < result_length - 1:
            assert result[i + 1][:chunk_overlap_test_target] in result[i]


def test_split_content_semantic_strategy(mocker):
    # Mock the SemanticChunkerBedrockEmbeddings and its dependencies
    mocker.patch(
        'genai_core.chunking_strategies.semantic.SemanticChunkerBedrockEmbeddings',
        return_value=MagicMock(bedrock_embeddings=MagicMock())
    )
    
    # Mock workspace and document
    workspace = {
        "chunking_strategy": "semantic",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "breakpoint_threshold_amount": 90.0,
        "use_custom_loaders": False
    }
    document = {"document_id": "test-doc-id"}
    
    # Test content
    # noinspection SpellCheckingInspection
    content = '인공지능은 현대 사회의 다양한 분야에 빠르게 확산되고 있습니다. 의료 분야에서는 환자의 진단을 보조하거나 신약 개발을 가속화하는 데 활용되며, 금융 분야에서는 이상 거래 탐지나 투자 전략 최적화에 사용됩니다. 또한, 제조업에서는 불량품을 실시간으로 감지하거나 생산 라인을 자동화하는 데 기여하고 있습니다. 이처럼 인공지능은 반복적이고 복잡한 업무를 자동화함으로써 인간의 부담을 줄이고, 보다 창의적인 작업에 집중할 수 있도록 도와줍니다. 그러나 동시에 알고리즘의 편향성, 개인정보 보호, 일자리 대체와 같은 윤리적 문제들도 함께 제기되고 있습니다. 따라서 인공지능 기술을 도입할 때는 기술적 효율성뿐만 아니라 사회적 영향에 대한 균형 있는 접근이 필요합니다.'
    
    # Mock the SemanticChunkerWithMaxChunkLength.split_text method
    # noinspection SpellCheckingInspection
    mock_split_text = mocker.patch(
        'genai_core.chunking_strategies.semantic.SemanticChunkerWithMaxChunkLength.split_text',
        return_value=[
            '인공지능은 현대 사회의 다양한 분야에 빠르게 확산되고 있습니다. 의료 분야에서는 환자의 진단을 보조하거나 신약 개발을 가속화하는 데 활용되며, 금융 분야에서는 이상 거래 탐지나 투자 전략 최적화에 사용됩니다. 또한, 제조업에서는 불량품을 실시간으로 감지하거나 생산 라인을 자동화하는 데 기여하고 있습니다.',
            '이처럼 인공지능은 반복적이고 복잡한 업무를 자동화함으로써 인간의 부담을 줄이고, 보다 창의적인 작업에 집중할 수 있도록 도와줍니다. 그러나 동시에 알고리즘의 편향성, 개인정보 보호, 일자리 대체와 같은 윤리적 문제들도 함께 제기되고 있습니다. 따라서 인공지능 기술을 도입할 때는 기술적 효율성뿐만 아니라 사회적 영향에 대한 균형 있는 접근이 필요합니다.',
        ]
    )
    
    # Call the function
    result = split_content(workspace, document, content)
    
    # Verify results
    assert isinstance(result, list)
    assert len(result) == 2
    # noinspection SpellCheckingInspection
    assert result == [
        '인공지능은 현대 사회의 다양한 분야에 빠르게 확산되고 있습니다. 의료 분야에서는 환자의 진단을 보조하거나 신약 개발을 가속화하는 데 활용되며, 금융 분야에서는 이상 거래 탐지나 투자 전략 최적화에 사용됩니다. 또한, 제조업에서는 불량품을 실시간으로 감지하거나 생산 라인을 자동화하는 데 기여하고 있습니다.',
        '이처럼 인공지능은 반복적이고 복잡한 업무를 자동화함으로써 인간의 부담을 줄이고, 보다 창의적인 작업에 집중할 수 있도록 도와줍니다. 그러나 동시에 알고리즘의 편향성, 개인정보 보호, 일자리 대체와 같은 윤리적 문제들도 함께 제기되고 있습니다. 따라서 인공지능 기술을 도입할 때는 기술적 효율성뿐만 아니라 사회적 영향에 대한 균형 있는 접근이 필요합니다.',
    ]
    mock_split_text.assert_called_once()


def test_split_content_unsupported_strategy():
    # Mock workspace and document with unsupported strategy
    workspace = {
        "chunking_strategy": "unsupported",
        "chunk_size": 500,
        "chunk_overlap": 50
    }
    document = {"document_id": "test-doc-id"}
    content = "This is a test content."
    
    # Verify that an error is raised for unsupported strategy
    with pytest.raises(CommonError, match="Chunking strategy not supported: unsupported"):
        split_content(workspace, document, content)


def test_split_content_with_custom_loaders_and_augmentation(mocker):
    # Mock environment variable
    mocker.patch("genai_core.chunks.AUGMENT_CHUNKS", True)
    
    # Mock the augment_chunk function
    mocker.patch(
        "genai_core.chunks.augment_chunk",
        side_effect=lambda chunk, doc: f"Augmented: {chunk}"
    )
    
    # Mock workspace and document
    workspace = {
        "chunking_strategy": "recursive",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "use_custom_loaders": True
    }
    document = {"document_id": "test-doc-id"}
    
    # Test content that will be split into multiple chunks
    content = "This is a test content. " * 100
    
    # Call the function
    result = split_content(workspace, document, content)
    
    # Verify results
    assert isinstance(result, list)
    assert len(result) > 0
    # Check that all chunks are augmented
    for chunk in result:
        assert chunk.startswith("Augmented: ")


def test_split_content_null_character_replacement():
    # Mock workspace and document
    workspace = {
        "chunking_strategy": "recursive",
        "chunk_size": 500,
        "chunk_overlap": 50,
        "use_custom_loaders": False
    }
    document = {"document_id": "test-doc-id"}
    
    # Test content with null characters
    content = "This is a test\x00 with null characters\x00."
    
    # Call the function
    result = split_content(workspace, document, content)
    
    # Verify results
    assert isinstance(result, list)
    assert len(result) == 1
    # Check that null characters are replaced
    assert "\x00" not in result[0]
    assert "\uFFFD" in result[0]


def test_list_chunking_strategies():
    # Call the function
    result = list_chunking_strategies()

    # Verify results
    assert isinstance(result, list)
    assert len(result) == 2  # RecursiveChunkingStrategy and SemanticChunkingStrategy
    
    # Check structure of each strategy
    for strategy in result:
        assert isinstance(strategy, dict)
        assert "name" in strategy
        assert "display_name" in strategy
        assert "description" in strategy
        assert "parameters" in strategy
    
    # Verify specific strategies are present
    strategy_names = [s["name"] for s in result]
    assert "recursive" in strategy_names
    assert "semantic" in strategy_names
