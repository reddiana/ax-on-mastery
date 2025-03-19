import warnings
warnings.filterwarnings('ignore')
# 방법 3: 패턴 매칭으로 langchain 관련 경고만 필터링
warnings.filterwarnings('ignore',
                        message='.*langchain.*',
                        category=DeprecationWarning)
warnings.filterwarnings('ignore', message='Importing chat models from langchain is deprecated.')
import logging
import os
import sys
import boto3
from botocore.config import Config
from ragas_utils import QuestionAnswerGenerator
from ragas_utils import DocumentEvaluator

import dotenv
dotenv.load_dotenv()

from genai_core.documents import DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME
from genai_core.types import (
    CommonError
)
from genai_core.workspaces import (
    get_workspace
)

from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_recall
)
from langchain.docstore.document import Document
from typing import List, Dict
import pandas as pd

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")

WORKSPACES_TABLE_NAME = os.environ.get("WORKSPACES_TABLE_NAME")
DOCUMENTS_TABLE_NAME = os.environ.get("DOCUMENTS_TABLE_NAME")
UPLOAD_BUCKET_NAME = os.environ.get("UPLOAD_BUCKET_NAME")
PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME")

# DynamoDB 클라이언트 생성
dynamodb = boto3.resource('dynamodb')
documents_table = dynamodb.Table(DOCUMENTS_TABLE_NAME)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# S3 클라이언트 초기화
s3_client = boto3.client('s3')
# Amazon Bedrock 클라이언트
# Bedrock의 Cross region inference configuration
bedrock_config = Config(
    region_name = 'us-west-2',  # 기본 리전
    retries = dict(
        max_attempts = 10,
        mode = 'adaptive'
    ),
    max_pool_connections=50
)
bedrock_client = boto3.client('bedrock-runtime', config=bedrock_config)

def print_all_environment_variables():
    # Print all the environment variables with sorted keys
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")

def get_document(workspace_id: str, document_id: str):
    response = documents_table.get_item(
        Key={"workspace_id": workspace_id, "document_id": document_id}
    )
    document = response.get("Item")

    return document

def list_documents(
        workspace_id: str,
        document_type: str,
        last_document_id: str = None,
        page_size: int = 100,
        parent_document_id: str = None,
):
    workspace = get_workspace(workspace_id)
    if not workspace:
        raise CommonError("Workspace not found")

    scan_index_forward = True
    if document_type == "text" or document_type == "qna":
        scan_index_forward = False

    sort_key_prefix = f"{document_type}/"
    if parent_document_id != None:
        sort_key_prefix = sort_key_prefix + f"{parent_document_id}/"

    if last_document_id:
        last_document = get_document(workspace_id, last_document_id)
        if not last_document:
            raise CommonError("Last document not found")
        last_document_compound_sort_key = last_document["compound_sort_key"]

        response = documents_table.query(
            IndexName=DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME,
            KeyConditionExpression="workspace_id = :workspace_id AND "
                                   + "begins_with(compound_sort_key, :sort_key_prefix)",
            ExclusiveStartKey={
                "workspace_id": workspace_id,
                "document_id": last_document_id,
                "compound_sort_key": last_document_compound_sort_key,
            },
            ExpressionAttributeValues={
                ":workspace_id": workspace_id,
                ":sort_key_prefix": sort_key_prefix,
            },
            Limit=page_size,
            ScanIndexForward=scan_index_forward,
        )
    else:
        response = documents_table.query(
            IndexName=DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME,
            KeyConditionExpression="workspace_id = :workspace_id AND "
                                   + "begins_with(compound_sort_key, :sort_key_prefix)",
            ExpressionAttributeValues={
                ":workspace_id": workspace_id,
                ":sort_key_prefix": sort_key_prefix,
            },
            Limit=page_size,
            ScanIndexForward=scan_index_forward,
        )

    items = response["Items"]
    last_evaluated_key = response.get("LastEvaluatedKey", {})
    last_document_id = last_evaluated_key.get("document_id", None)

    return {
        "items": items,
        "last_document_id": last_document_id,
    }

def process_large_file(s3_response):
    for line in s3_response['Body'].iter_lines():
        yield line.decode('utf-8')

def prepare_documents_for_ragas(documents: List[Dict]) -> List[Document]:
    """문서를 RAGAS 평가에 적합한 형식으로 변환"""

    # 파일 크기 제한 (128K 문자)
    MAX_CHARS = 128 * 1024
    result_docs = []
    for idx, doc in enumerate(documents, start=1):
        workspace_id = doc["workspace_id"]
        document_id = doc["document_id"]
        if workspace_id and document_id:
            # Read the contents of the file form the following S3 location.
            # S3 Bucket: PROCESSING_BUCKET_NAME
            # Object Key: /<workspace_id>/<document_id>/content.txt
            # (Caution) The file above can be large exceeding the input token limits to LLMs.
            try:
                # S3에서 파일 읽기
                s3_key = f"/{workspace_id}/{document_id}/content.txt"
                # 파일 크기 정보 가져오기
                head_response = s3_client.head_object(
                    Bucket=PROCESSING_BUCKET_NAME,
                    Key=s3_key.lstrip('/')
                )
                total_size = head_response['ContentLength']
                response = s3_client.get_object(
                    Bucket=PROCESSING_BUCKET_NAME,
                    Key=s3_key.lstrip('/')  # 앞의 '/' 제거
                )

                # 파일 내용 처리
                content = ""
                byte_count = 0

                for line in process_large_file(response):
                    line_bytes = (line + "\n").encode('utf-8')
                    if byte_count + len(line_bytes) > MAX_CHARS:
                        break
                    content += line + "\n"
                    byte_count += len(line_bytes)

                doc_obj = Document(
                    page_content=content[:MAX_CHARS],  # 최대 크기로 제한
                    metadata={
                        'workspace_id': workspace_id,
                        'document_id': document_id,
                        'source': s3_key,
                        'original_size_bytes': total_size,
                        'read_size_bytes': min(byte_count, MAX_CHARS),
                        'read_size_chars': len(content)
                    }
                )
                result_docs.append(doc_obj)
            except Exception as e:
                print(f"Error processing document {document_id}: {str(e)}")
                continue

    return result_docs

    # return [
    #     Document(
    #         page_content=doc.get('content', ''),
    #         metadata={
    #             'location': doc.get('title', ''),
    #             'doc_id': doc.get('id', '')
    #         }
    #     ) for doc in documents
    # ]

def create_evaluation_questions(documents: List[Document]) -> List[Dict]:
    """각 문서에 대한 평가 질문 생성"""
    # 여기서는 간단한 예시 질문을 생성합니다
    # 실제 환경에서는 문서 내용에 기반한 의미있는 질문을 생성해야 합니다
    return [
        {
            "question": f"What is the main topic of document {doc.metadata['document_id']}?",
            "context": [doc.page_content],
            "answer": "This is a sample answer"  # 실제 답변으로 대체 필요
        }
        for doc in documents
    ]

def evaluate_documents(documents: List[Dict]):
    """문서들에 대한 RAGAS 평가 수행"""
    # 문서 준비
    prepared_docs = prepare_documents_for_ragas(documents)

    # 평가 질문 생성
    evaluation_data = create_evaluation_questions(prepared_docs)

    # DataFrame 생성
    eval_df = pd.DataFrame(evaluation_data)

    # RAGAS 평가 수행
    metrics = [
        faithfulness,
        answer_relevancy,
        context_recall
    ]

    try:
        results = evaluate(
            eval_df,
            metrics=metrics
        )
        return results
    except Exception as e:
        print(f"평가 중 오류 발생: {str(e)}")
        return None

def print_evaluation_results(results):
    """평가 결과 출력"""
    if results is None:
        print("평가 결과가 없습니다.")
        return

    print("\n=== RAGAS 평가 결과 ===")
    for metric_name, score in results.items():
        print(f"{metric_name}: {score:.3f}")
    print("=====================")

def main():
    # QuestionAnswerGenerator 초기화
    qa_generator = QuestionAnswerGenerator(
        bedrock_client=bedrock_client,
        question_model_id="anthropic.claude-3-5-haiku-20241022-v1:0",
        question_model_kwargs={
            "temperature": 0.5,
            "top_p": 0.9,
            "max_tokens": 2048
        },
        reference_model_kwargs={
            "temperature": 0.3,
            "max_tokens": 2048,
            "model": "gpt-4o-mini",
            "max_retries": 3
        },
        max_workers=3
    )

    # TODO: 아래 워크스페이스의 문서를 조회하는 부분도 DocumentEvaluator 내부로 통합할 것.
    workspace_id = "8e446443-32f0-4dfd-af20-e4bdf5bf0156"
    document_type = "file"
    response = list_documents(workspace_id, document_type)
    print(f"Response: {response}")

    # DocumentEvaluator 초기화
    evaluator = DocumentEvaluator(
        workspace_id=workspace_id,
        s3_client=s3_client,
        bucket_name=PROCESSING_BUCKET_NAME,
        qa_generator=qa_generator,
        use_chunks=True,
        max_chunks=10
    )

    if response and "items" in response:
        # 평가 실행
        results = evaluator.evaluate_documents(response["items"])

        # 결과 출력
        evaluator.print_evaluation_results(results)
    else:
        logger.error("No documents found for evaluation.")

    # documents = response["items"]
    # [print(f"Documents: {doc}") for doc in documents]
    #
    # # RAGAS 평가 수행
    # evaluation_results = evaluate_documents(documents)
    # print_evaluation_results(evaluation_results)
    #
    # # 개별 문서에 대한 상세 평가 결과 저장
    # for doc in documents:
    #     doc_id = doc.get('id')
    #     doc_evaluation = evaluate_documents([doc])  # 단일 문서 평가
    #
    #     # 평가 결과를 DB나 파일에 저장
    #     # save_evaluation_results(doc_id, doc_evaluation)


if __name__ == "__main__":
    main()
