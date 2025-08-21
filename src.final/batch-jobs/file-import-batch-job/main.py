import os
import boto3
import genai_core.types
import genai_core.chunks
import genai_core.documents
import genai_core.workspaces
import genai_core.aurora.create
from langchain_community.document_loaders import S3FileLoader

WORKSPACE_ID = os.environ.get("WORKSPACE_ID")
DOCUMENT_ID = os.environ.get("DOCUMENT_ID")
INPUT_BUCKET_NAME = os.environ.get("INPUT_BUCKET_NAME")
INPUT_OBJECT_KEY = os.environ.get("INPUT_OBJECT_KEY")
PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME")
PROCESSING_OBJECT_KEY = os.environ.get("PROCESSING_OBJECT_KEY")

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

        # S3에 저장되어 있는 문서를 로드하고 텍스트 형태로 파싱함
        extension = os.path.splitext(INPUT_OBJECT_KEY)[-1].lower()
        if extension == ".txt":
            s3_object = s3_client.get_object(
                Bucket=INPUT_BUCKET_NAME, Key=INPUT_OBJECT_KEY
            )
            content = s3_object["Body"].read().decode("utf-8")
        else:
            # 워크스페이스의 useCustomLoaders 옵션 확인
            use_custom_loaders = workspace.get("use_custom_loaders", False)

            # PDF 파일이고 useCustomLoaders가 활성화된 경우 커스텀 로더 사용
            if extension == ".pdf" and use_custom_loaders:
                # (2025-07-29) KSH: Moved the import of CustomPDFLoader to the relevant section.
                from genai_core.document_processor.pdf_loader import CustomPDFLoader

                loader = CustomPDFLoader(INPUT_BUCKET_NAME, INPUT_OBJECT_KEY)
                print(f"Using custom PDF loader: {loader}")
                docs = loader.load()
                content = "\n".join(doc.page_content for doc in docs)

            # 그 외의 경우 기존 S3FileLoader 사용
            else:
                loader = S3FileLoader(INPUT_BUCKET_NAME, INPUT_OBJECT_KEY)
                print(f"Using default S3FileLoader: {loader}")
                docs = loader.load()
                content = docs[0].page_content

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

        # ------------------------------------------------------------
        # Embedding and Indexing

        # 청크를 임베딩으로 변환 후 벡터 저장소에 저장
        genai_core.chunks.store_chunks(
            workspace=workspace,
            document=document,
            document_sub_id=None,
            chunks=chunks,
            chunk_complements=None,
            replace=True,
        )
    except Exception as error:
        genai_core.documents.set_status(WORKSPACE_ID, DOCUMENT_ID, "error")
        print(error)
        raise error


if __name__ == "__main__":
    main()
