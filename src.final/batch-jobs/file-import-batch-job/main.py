import os
import boto3
import genai_core.types
import genai_core.chunks
import genai_core.documents
import genai_core.workspaces
import genai_core.aurora.create
from genai_core.models import is_openai_api_key_valid

WORKSPACE_ID = os.environ.get("WORKSPACE_ID")
DOCUMENT_ID = os.environ.get("DOCUMENT_ID")
INPUT_BUCKET_NAME = os.environ.get("INPUT_BUCKET_NAME")
INPUT_OBJECT_KEY = os.environ.get("INPUT_OBJECT_KEY")
PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME")
PROCESSING_OBJECT_KEY = os.environ.get("PROCESSING_OBJECT_KEY")

# (2025-10-01) KSH: 메타데이터 추출 및 청크에 추가 기능 추가
COMPLEMENT_CHUNKS_WITH_METADATA = os.environ.get("COMPLEMENT_CHUNKS_WITH_METADATA", "false").lower() == "true"

s3_client = boto3.client("s3")


def main():
    print("Starting file converter batch job")
    print("Workspace ID: {}".format(WORKSPACE_ID))
    print("Document ID: {}".format(DOCUMENT_ID))
    print("Input bucket name: {}".format(INPUT_BUCKET_NAME))
    print("Input object key: {}".format(INPUT_OBJECT_KEY))
    print("Output bucket name: {}".format(PROCESSING_BUCKET_NAME))
    print("Output object key: {}".format(PROCESSING_OBJECT_KEY))

    workspace = genai_core.workspaces.get_workspace(WORKSPACE_ID)
    if not workspace:
        raise genai_core.types.CommonError(f"Workspace {WORKSPACE_ID} does not exist")

    document = genai_core.documents.get_document(WORKSPACE_ID, DOCUMENT_ID)
    if not document:
        raise genai_core.types.CommonError(
            f"Document {WORKSPACE_ID}/{DOCUMENT_ID} does not exist"
        )

    # ------------------------------------------------------------

    try:
        # Parsing

        content = genai_core.chunks.parse_document(
            workspace,
            INPUT_BUCKET_NAME,
            INPUT_OBJECT_KEY
        )

        if (
            INPUT_BUCKET_NAME != PROCESSING_BUCKET_NAME
            and INPUT_OBJECT_KEY != PROCESSING_OBJECT_KEY
        ):
            s3_client.put_object(
                Bucket=PROCESSING_BUCKET_NAME, Key=PROCESSING_OBJECT_KEY, Body=content
            )

        # ------------------------------------------------------------
        # Chunking

        # 전체 내용을 여러 청크로 나눔
        chunks = genai_core.chunks.split_content(
            workspace,
            document,
            content,
        )

        # # ------------------------------------------------------------
        # # (2025-10-01) KSH: 메타데이터 추출 및 청크에 추가
        # chunk_complements = None
        # if COMPLEMENT_CHUNKS_WITH_METADATA and is_openai_api_key_valid():
        #     from genai_core.chunk_metadata_extractor import ChunkMetadataExtractor
        #     print("🔍 Extracting metadata for chunks...")
        #     extractor = ChunkMetadataExtractor()
        #     chunk_complements = extractor.extract_chunk_metadata(chunks)
        #     print(f"✅ Extracted metadata for {len(chunk_complements)} chunks")
        # elif COMPLEMENT_CHUNKS_WITH_METADATA:
        #     print("⚠️ WARNING: Skipping metadata extraction because OPENAI_API_KEY is not set or valid.")

        # ------------------------------------------------------------
        # Embedding and Indexing

        # 청크를 임베딩으로 변환 후 벡터 저장소에 저장
        genai_core.chunks.store_chunks(
            workspace=workspace,
            document=document,
            document_sub_id=None,
            chunks=chunks,
            # chunk_complements (메타데이터)는 Lazy하게 처리 (if extract_metadata = True)
            chunk_complements=None,
            replace=True,
        )
    except Exception as error:
        genai_core.documents.set_status(WORKSPACE_ID, DOCUMENT_ID, "error")
        print(error)
        raise error


if __name__ == "__main__":
    main()
