import argparse
import os
import sys
from contextlib import redirect_stdout

import genai_core.clients
from botocore.config import Config
from langchain_aws import BedrockEmbeddings
from langchain_community.document_loaders import S3FileLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")

import boto3
from moto import mock_aws
from genai_core.document_processor.pdf_loader import CustomPDFLoader

class LangchainBedrockEmbeddings:
    def __init__(self, model: str = "amazon.titan-embed-text-v2:0", region: str = "us-west-2"):
        super().__init__()
        self.model = model
        self.region = region

        # Amazon Bedrock 클라이언트 - Self-defined
        # bedrock_config = Config(
        #     region_name = region,
        #     retries = dict(
        #         max_attempts = 10,
        #         mode = 'adaptive'
        #     ),
        #     max_pool_connections=50
        # )
        # self.bedrock_client = boto3.client('bedrock-runtime', config=bedrock_config)
        # self.bedrock_embeddings = BedrockEmbeddings(
        #     client=self.bedrock_client,
        #     model_id=model
        # )

        # GenAI Core 이용
        self.bedrock_client = genai_core.clients.get_bedrock_client()
        self.bedrock_embeddings = BedrockEmbeddings(
            client=self.bedrock_client,
            model_id=model
        )

def perform_import(file_path, custom_loader):
    document = {
        "workspace_id": "example_workspace_id",
        "document_id": "example_document_id",
        "path": file_path,
    }

    aws_region = os.environ.get("AWS_REGION", "ap-northeast-2")
    upload_bucket_name = os.environ.get("UPLOAD_BUCKET_NAME", "upload-bucket")
    extension = os.path.splitext(file_path)[-1].lower()
    file_name = os.path.basename(file_path)

    try:
        with mock_aws():
            s3_client = boto3.client('s3', region_name=aws_region)
            s3_client.create_bucket(
                Bucket=upload_bucket_name,
                CreateBucketConfiguration={
                    "LocationConstraint": aws_region
                },
            )
            # S3에 파일 업로드
            s3_client.upload_file(
                Filename=file_path,
                Bucket=upload_bucket_name,
                Key=file_name
            )
            print(s3_client.list_objects(Bucket=upload_bucket_name))

            if extension == ".txt":
                object = s3_client.get_object(
                    Bucket=upload_bucket_name, Key=file_name
                )
                content = object["Body"].read().decode("utf-8")
            else:
                use_custom_loader = custom_loader

                if extension == ".pdf" and use_custom_loader:
                    # PDF 파일이고 커스텀 로더 사용
                    loader = CustomPDFLoader(upload_bucket_name, file_name)
                    print(f"Using custom PDF loader: {loader}")
                    docs = loader.load()
                    content = "\n".join(doc.page_content for doc in docs)
                else:
                    # 그 외의 경우 기본 로더 사용
                    loader = S3FileLoader(upload_bucket_name, file_name)
                    print(f"Using default S3FileLoader: {loader}")
                    docs = loader.load()
                    content = docs[0].page_content if docs else ""

        print(f"파일 내용 (최초 200 글자): {content[:200]}... ")
        # "파일이름.txt" 파일에 내용 저장
        base_dir = os.path.dirname(file_path) or "."
        output_dir = os.path.join(base_dir, "outputs")
        output_file_path = os.path.join(output_dir, f"{file_name}.txt")
        print(f"파일 내용을 다음 경로에 저장: {output_file_path}")
        os.makedirs(os.path.dirname(output_file_path), exist_ok=True)
        with open(output_file_path, "w", encoding="utf-8") as output_file:
            output_file.write(content)

        from langchain_experimental.text_splitter import SemanticChunker
        langchain_bedrock_embeddings = LangchainBedrockEmbeddings(region=aws_region)

        recursive_chunker = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        # File Import Batch main.py와 동일한 함수 사용.
        text_data = recursive_chunker.split_text(content)
        text_data = [text.replace("\x00", "\uFFFD") for text in text_data]
        print(f"(LangChain Recursive Character Text Splitter) 문서 분할 결과: {len(text_data)}개의 청크 생성됨")
        with open("outputs/langchain-recursive-chunks.txt", "w", encoding="utf-8") as f:
            with redirect_stdout(f):
                for i, chunk in enumerate(text_data):
                    print("#" * 100)
                    print(chunk)
                    # 콘솔에도 출력
                    print("#" * 100, file=sys.stderr)
                    print(chunk, file=sys.stderr)

        semantic_chunker = SemanticChunker(
            embeddings=langchain_bedrock_embeddings.bedrock_embeddings,
            breakpoint_threshold_amount=93.0,
            # number_of_chunks=3
        )
        # LangChain Semantic Chunker create_documents 함수 사용
        docs = semantic_chunker.create_documents([content])
        print(f"(LangChain Semantic Chunker) 문서 분할 결과: {len(docs)}개의 청크 생성됨")
        with open("outputs/langchain-semantic-chunks.txt", "w", encoding="utf-8") as f:
            with redirect_stdout(f):
                for i, doc in enumerate(docs):
                    print("#" * 100)
                    print(doc.page_content)
                    # 콘솔에도 출력
                    print("#" * 100, file=sys.stderr)
                    print(doc.page_content, file=sys.stderr)
    except Exception as e:
        print(f"파일 임포트 중 오류 발생: {e}")
        raise e

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="LangChain 시맨틱 분할 테스트")

    # .env 파일 경로
    parser.add_argument(
        "-e",
        "--env",
        type=str,
        default=os.path.join(os.path.dirname(__file__), "../../.env"),
        help=".env 파일의 경로 (기본값: 프로젝트 루트 경로의 .env)",
    )

    # 임포트할 파일
    parser.add_argument(
        "-f",
        "--file-path",
        type=str,
        required=True,
        help="임포트할 파일 경로 (예: /path/to/file.txt)",
    )

    # 커스텀 로더 사용 여부
    parser.add_argument(
        "-c",
        "--custom-loader",
        action="store_true",
        default=False,
        help="커스텀 로더를 사용하여 파일을 임포트합니다.",
    )

    args = parser.parse_args()

    print(f"Loading environment variables from {args.env}")
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=args.env, override=True)

    print("############## Environment Variables: ##############")
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")
    print("############## End of Environment Variables ##############")

    perform_import(file_path=args.file_path, custom_loader=args.custom_loader)
