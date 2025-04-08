import dotenv
dotenv.load_dotenv()
import warnings
# 방법 3: 패턴 매칭으로 langchain 관련 경고만 필터링
warnings.filterwarnings('ignore',
                        message='.*langchain.*',
                        category=DeprecationWarning)
warnings.filterwarnings('ignore', message='Importing chat models from langchain is deprecated.')

import os
import sys
here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")

import boto3
from botocore.config import Config
from genai_core.documents import DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME
from genai_core.types import CommonError
from ragas.dataset_schema import EvaluationResult

from datetime import datetime
import traceback
import uuid
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)
from botocore.exceptions import ClientError
import pandas as pd
from humanfriendly.text import dedent
from langchain.prompts import PromptTemplate
from langchain.prompts import ChatPromptTemplate, HumanMessagePromptTemplate
from langchain.schema import SystemMessage
# from langchain_community.chat_models import ChatOpenAI
from langchain_openai import ChatOpenAI
from langchain.docstore.document import Document
from langchain_aws import ChatBedrock
from ragas import evaluate
from ragas.metrics import faithfulness, answer_relevancy, context_recall, context_precision, answer_correctness
from typing import List, Dict, Generator
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Optional
from datasets import Dataset
from tabulate import tabulate
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String

WORKSPACES_TABLE_NAME = os.environ.get("WORKSPACES_TABLE_NAME")
DOCUMENTS_TABLE_NAME = os.environ.get("DOCUMENTS_TABLE_NAME")
UPLOAD_BUCKET_NAME = os.environ.get("UPLOAD_BUCKET_NAME")
PROCESSING_BUCKET_NAME = os.environ.get("PROCESSING_BUCKET_NAME")

# S3 클라이언트 초기화
s3_client = boto3.client('s3')

# DynamoDB 클라이언트 생성
dynamodb = boto3.resource('dynamodb')
documents_table = dynamodb.Table(DOCUMENTS_TABLE_NAME)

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

from genai_core.registry import registry
from genai_core.workspaces import get_workspace
import adapters  # (중요) noqa: F401 Needed to register the adapters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
logging.getLogger("langchain_core.callbacks.manager").setLevel(logging.ERROR)

# ThrottlingException 클래스 정의
class ThrottlingException(Exception):
    pass

# Tenacity Retry 관련
def log_retry_attempt(retry_state):
    """재시도 전 로깅"""
    if retry_state.attempt_number > 1:  # 첫 시도가 아닌 경우에만
        logger.warning(
            f"Retry attempt {retry_state.attempt_number} after {retry_state.outcome.exception()}, "
            f"next retry in {retry_state.next_action.sleep} seconds"
        )

def log_after_retry(retry_state):
    """재시도 후 로깅"""
    if retry_state.attempt_number > 1:  # 첫 시도가 아닌 경우에만
        logger.info(f"Completed retry attempt {retry_state.attempt_number}")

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

class QuestionAnswerGenerator:
    def __init__(
            self,
            response_llm_provider: str = "bedrock",
            response_llm_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0",
            question_model_id: str = "anthropic.claude-3-5-haiku-20241022-v1:0",
            question_model_kwargs: Optional[Dict] = None,
            reference_model_kwargs: Optional[Dict] = None,
            max_workers=3
    ):
        self.bedrock_client = bedrock_client
        self.response_llm_provider = response_llm_provider
        self.response_llm_model_id = response_llm_model_id
        # 응답 모델은 설정할 필요없음 - RAG 시스템 내부에서 관리 #

        # Claude 설정 - 질문 생성 모델
        self.question_model_kwargs = question_model_kwargs or {
            "temperature": 0.5,
            "top_p": 0.9,
            "max_tokens": 2048,
        }
        # 모델 초기화 - 질문 생성 모델
        # model_id alt: "anthropic.claude-3-5-sonnet-20241022-v2:0"
        self.question_llm = ChatBedrock(
            model_id=question_model_id,
            client=self.bedrock_client,
            model_kwargs=self.question_model_kwargs
        )

        # GPT 설정 - 기준값 모델
        self.reference_model_kwargs = reference_model_kwargs or {
            "temperature": 0.3,
            "max_tokens": 2048,
            "model": "gpt-4o-mini",
            "max_retries": 3
        }
        self.reference_llm = ChatOpenAI(**self.reference_model_kwargs)

        # 프롬프트 템플릿 초기화
        self.question_prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=dedent("""
                다음에 주어지는 <context></context> XML 태그 안의 문맥 정보만을 바탕으로,
                사전 지식은 제외하고, 아래 요구사항에 기반하여 질문들만 생성해주세요.

                당신은 교수입니다. 당신의 임무는 다가오는 퀴즈/시험을 위해 \
                {num_questions} 개의 문제를 출제하는 것입니다. \
                문제들은 문서 전반에 걸쳐 다양한 성격을 가져야 합니다. 문제에는 선택지가 포함되어서는 안 되며, \
                주어진 문맥 정보에 한정해서 문제를 출제하세요.
                문제는 예의를 갖추어 경어체로 제시해 주세요.

                응답은 다음과 같은 JSON 응답만 제공해주세요.
                다른 설명이나 부가 내용 없이 JSON만 응답하세요.
                정확히 {num_questions} 개의 질문만 생성해주세요. 더 많거나 적은 수의 질문을 생성하지 마십시오.
                [
                    {
                        "question": "질문 내용"
                    },
                    ...
                ]
                """)
            ),
            HumanMessagePromptTemplate.from_template("<context>{text}</context>")
        ])

        self.reference_prompt = PromptTemplate(
            template=dedent("""
                다음 규칙들을 따라 아래의 문서 내용을 바탕으로 아래의 질문에 대한 답변을 생성해 주세요:
                    - 문서의 내용에 충실하게 작성해주세요.
                    - 답변할 때 <context>와 </context>와 같은 XML 태그를 삽입하지 마세요.
                    - 최대한 자세히 작성해주세요.
                    - 공손하고 정중하게 답변해주세요.
                    - 문맥에서 확실한 답을 찾을 수 있는 경우에만 답변하세요.
                    - 서문은 생략하세요.
                    - 최대 3문장으로 답변하고, 답변을 간단명료하게 유지하세요.
                    - 문맥에서 답을 찾을 수 없는 경우, "주어진 문맥에서 답을 찾을 수 없습니다."라고만 답하세요.
                
                문서 내용:
                {text}
                
                질문:
                {question}
            """),
            input_variables=["text", "question"]
        )

        self.max_workers = max_workers

    @staticmethod
    def print_datasets(datasets: List[Dict], doc_id: str = None):
        """
        데이터셋을 가독성 좋게 출력하는 함수
        Args:
            datasets: 질문-답변-기준답변-컨텍스트 리스트
            doc_id: 문서 ID (선택사항)
        """
        if not datasets:
            logger.info(f"Document[{doc_id}]: No QA pairs generated")
            return

        header = f"\n{'='*80}\n"
        if doc_id:
            header += f"Document ID: {doc_id}\n"
        header += f"Generated {len(datasets)} datasets\n{'-' * 80}"

        logger.info(header)

        for idx, dataset in enumerate(datasets, 1):
            # 컨텍스트 처리
            retrieved_contexts = dataset.get('retrieved_contexts', [])
            formatted_contexts = []
            for ctx in retrieved_contexts:
                if len(ctx) > 200:
                    formatted_ctx = ctx[:200] + "..."
                else:
                    formatted_ctx = ctx
                formatted_contexts.append(formatted_ctx)

            # QA 쌍 출력
            dataset_text = f"\n{idx}. Question: {dataset.get('question', 'N/A')}\n"
            dataset_text += f"\tResponse: {dataset.get('response', 'N/A')}\n"
            dataset_text += f"\tReference: {dataset.get('reference', 'N/A')}\n"
            dataset_text += f"\tRetrieved contexts [{len(retrieved_contexts)}]:\n"
            for ctx_idx, ctx in enumerate(formatted_contexts, 1):
                dataset_text += f"\t\t[{ctx_idx}] {ctx}\n"
            logger.info(dataset_text)
        logger.info('='*80 + '\n')

    @retry(
        stop=stop_after_attempt(20),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=log_after_retry
    )
    def _generate_questions(self, messages):
        """질문 생성을 위한 재시도 로직"""
        return self.question_llm.predict_messages(messages)

    @retry(
        stop=stop_after_attempt(20),
        wait=wait_exponential(multiplier=1, min=4, max=60),
        retry=retry_if_exception_type(Exception),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=log_after_retry
    )
    def _generate_reference(self, prompt):
        """답변 생성을 위한 재시도 로직"""
        return self.reference_llm.predict(prompt)

    def generate_datasets_from_documents(self, doc: Document, num_questions: int = 2, current_idx: int = None, total_docs: int = None) -> (List[Dict], List[Dict]):
        """단일 문서에 대한 질문-답변 쌍 생성"""
        try:
            # 진행 상황 로깅
            if current_idx and total_docs:
                logger.info(f"{'=' * 80}")
                logger.info(f"# 📍 Processing document {current_idx}/{total_docs} (ID: {doc.metadata.get('document_id', 'N/A')})")
                logger.info(f"{'=' * 80}\n")

            # 질문 생성
            messages = self.question_prompt.format_messages(
                text=doc.page_content,
                num_questions=num_questions
            )
            # 재시도 로직이 적용된 질문 생성 호출
            questions_response = self._generate_questions(messages)

            # 반환된 질문 데이터 가공
            try:
                questions = json.loads(questions_response.content)
            except json.JSONDecodeError:
                # JSON 추출 시도
                import re
                json_match = re.search(r'\[.*\]', questions_response.content, re.DOTALL)
                if json_match:
                    questions = json.loads(json_match.group())
                else:
                    logger.error(f"Could not parse JSON from response: {questions_response.content}")
                    return []

            # LLM이 num_questions 수보다 많은 질문을 반환하면 이를 처리
            questions = questions[:min(len(questions), num_questions)]

            datasets = []
            excluded_datasets = []  # 제외된 데이터 셋을 저장할 리스트
            # (핵심 부분) 각 질문에 대한 답변, 벡터 스토어로부터 조회된 컨텍스트 문서, 기준 답변 (Reference 혹은 Ground Truth라고 부름)를 생성합니다.
            # 1. 질문에 대한 답변: 사용자가 RAG 시스템에 대해 응답을 요청하는 LLM이 생성한 답변, 여기서는 Amazon Bedrock Claude 3.5 Sonnet V2 사용
            # 2. 벡터 스토어 컨텍스트 문서: Workspace ID에 설정된 벡터 스토어 (주로 오픈서치)로부터 조회된 컨텍스트 문서, 1과 함께 반환됨
            # 3. 기준 답변: 기준 답변은 편향을 제거하기 위하여 1.의 실제 답변을 하는 모델과는 다른 모델을 사용 (여기서는 기본적으로 gpt-4o-mini 사용)
            for q in questions:
                # Validate q.
                if not q:
                    logger.warning("Found none or empty one in generated questions! Continuing to the next one...")
                    continue

                # 재시도 로직이 적용된 답변 응답값 생성
                rag_response = self._generate_rag_response(
                    doc.metadata.get("workspace_id", None),
                    q["question"]
                )

                # 재시도 로직이 적용된 기준 답변 생성
                reference = self._generate_reference(
                    self.reference_prompt.format(
                        text=doc.page_content,
                        question=q["question"]
                    )
                )

                # RAGAS 데이터셋 포맷
                dataset = {
                    "user_input": q["question"],
                    "response": rag_response.get('content', ""),    # "reference"로 폴백을 할까?
                    "reference": reference,
                    "source_contexts": [doc.page_content],          # 소스 컨텍스트
                    # "retrieved_contexts": [doc.get('page_content') for docs in rag_response.metdata.documents],
                    "retrieved_contexts": [doc['page_content'] for doc in rag_response.get("metadata").get("documents")],
                    "document_id": doc.metadata.get('document_id', ''),
                    "workspace_id": doc.metadata.get('workspace_id', '')
                }

                # 답변을 찾을 수 없는 경우 처리
                if reference.strip() == "주어진 문맥에서 답을 찾을 수 없습니다.":
                    logger.warning(f"Could not find answer for question: '{q['question']}' in document {doc.metadata.get('document_id', '')}")
                    excluded_datasets.append(dataset)
                    continue

                datasets.append(dataset)

            if current_idx and total_docs:
                logger.info(f"{'=' * 80}")
                logger.info(f"# 📄 Document {current_idx}/{total_docs}: Generated {len(datasets)} datasets")
                logger.info(f"{'=' * 80}\n")
            return datasets, excluded_datasets

        except Exception as e:
            logger.error(f"Error processing document {doc.metadata.get('document_id', '')}: {str(e)}")
            logger.error(f"Stack trace:\n{traceback.format_exc()}")
            return []

    def generate_datasets_parallel(self, documents: List[Document],  num_questions: int = 2) -> List[Dict]:
        """병렬로 여러 문서의 질문-답변 쌍 생성"""
        all_daatasets = []
        all_excluded_datasets = []
        total_docs = len(documents)
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_doc = {
                executor.submit(
                    self.generate_datasets_from_documents,
                    doc,
                    num_questions,
                    current_idx=idx + 1,    # 현재 문서 인덱스 (1-based)
                    total_docs=total_docs    # 전체 문서 수
                ): doc
                for idx, doc in enumerate(documents)
            }

            for future in future_to_doc:
                try:
                    datasets, excluded_datasets = future.result()
                    all_daatasets.extend(datasets)
                    all_excluded_datasets.extend(excluded_datasets)
                except Exception as e:
                    doc = future_to_doc[future]
                    logger.error(f"Error processing document {doc.metadata.get('document_id', '')}: {str(e)}")

        if all_daatasets and len(all_daatasets):
            QuestionAnswerGenerator.print_datasets(all_daatasets)
        if all_excluded_datasets and len(all_excluded_datasets):
            QuestionAnswerGenerator.print_datasets(all_excluded_datasets)

        return all_daatasets

    @staticmethod
    def on_llm_new_token(user_id, session_id, *args, **kwargs):
        logger.debug("Streaming is disabled, ignoring token")
        return

    @retry(
        stop=stop_after_attempt(50),
        wait=wait_exponential(multiplier=1, min=4, max=120),
        retry=retry_if_exception_type(ThrottlingException),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        after=log_after_retry
    )
    def _run_model_with_retry(self, model, prompt, workspace_id, user_groups, advanced_rag):
        try:
            return model.run(
                prompt=prompt,
                workspace_id=workspace_id,
                user_groups=user_groups,
                images=[],      # 현재 버전에서는 멀티모달 평가는 미지원
                documents=[],
                videos=[],
                system_prompts={},
                advanced_rag=advanced_rag
            )
        except ClientError as e:
            if e.response['Error']['Code'] == 'ThrottlingException':
                raise ThrottlingException(e.response['Error']['Message'])
            raise
        except Exception as e:
            if 'ThrottlingException' in str(e):  # 에러 메시지에서 Throttling 체크
                raise ThrottlingException(str(e))
            raise

    def _generate_rag_response(self,
                               workspace_id,
                               question):
        if not workspace_id:
            # 만약 워크스페이스 ID가 없으면 예외 발생
            raise Exception("Workspace ID required to generate RAG response.")

        advanced_rag = False
        workspace = get_workspace(workspace_id)
        if not workspace:
            raise Exception(f"Workspace could not be found with the provided workspace id {workspace_id}.")
        advanced_rag = workspace.get("advanced_rag", False)

        # Acquire User ID from environment variable.
        user_id = os.environ.get("AXOM_USER_ID")
        if not user_id:
            raise Exception("AXOM_USER_ID required to access to RAG system.")
        user_groups = ["admin"]
        # Should be single turn.
        session_id = str(uuid.uuid4())

        # Model settings.
        model_kwargs = {
            "streaming": False,
            "maxTokens": 2048,
            "temperature": 0.1,
            "topP": 0.9,
            "seed": 0
        }

        # 답변 생성을 요청할 LLM 어댑터
        adapter = registry.get_adapter(f"{self.response_llm_provider}.{self.response_llm_model_id}")
        adapter.on_llm_new_token = lambda *args, **kwargs: QuestionAnswerGenerator.on_llm_new_token(
            user_id, session_id, *args, **kwargs
        )

        # Instantiate model and run it.
        model = adapter(
            model_id=self.response_llm_model_id,
            mode="chain",
            session_id=session_id,
            user_id=user_id,
            model_kwargs=model_kwargs,
        )
        # 현재 버전에서는 멀티모달 평가는 미지원.
        try:
            response = self._run_model_with_retry(
                model=model,
                prompt=question,
                workspace_id=workspace_id,
                user_groups=user_groups,
                advanced_rag=advanced_rag
            )
            return response
        except Exception as e:
            logger.error(f"Failed to generate RAG response after retries: {str(e)}, workspace_id = {workspace_id}, prompt = {question}, advanced_rag = {advanced_rag}")
            raise


class DocumentEvaluator:
    def __init__(self, workspace_id, qa_generator=None, num_questions=2, use_chunks=True, max_chunks=10):
        """
        DocumentEvaluator 초기화
        Args:
            workspace_id: 워크스페이스 ID
            s3_client: boto3 S3 클라이언트
            bucket_name: S3 버킷 이름
            qa_generator: QuestionAnswerGenerator 인스턴스
            use_chunks: 각 문서의 청크에 대해 데이터 셋을 생성할지 여부, False이면 문서 전체에서 질문을 생성
            max_chunks: 질문을 생성할 최대 청크 수, 위 use_chunks = True일 때만 의미가 있음
        """
        self.workspace_id = workspace_id
        self.s3_client = s3_client
        self.bucket_name = PROCESSING_BUCKET_NAME
        self.qa_generator = qa_generator
        self.num_questions = num_questions
        self.use_chunks = use_chunks
        self.max_chunks = max_chunks    # 위 use_chunks = True일 때만 의미가 있음
        self.metrics = [
            faithfulness,
            answer_relevancy,
            context_recall,
            context_precision,
            answer_correctness
        ]
        self.MAX_CHARS = 128 * 1024

    def process_large_file(self, s3_response) -> Generator[str, None, None]:
        """S3 응답에서 파일 내용을 스트리밍 방식으로 처리"""
        for line in s3_response['Body'].iter_lines():
            yield line.decode('utf-8')

    def prepare_documents_for_ragas(self, documents: List[Dict]) -> List[Document]:
        """문서를 RAGAS 평가에 적합한 형식으로 변환"""
        result_docs = []
        for idx, doc in enumerate(documents, start=1):
            try:
                workspace_id = doc["workspace_id"]
                document_id = doc["document_id"]

                if workspace_id and document_id:
                    s3_key = f"/{workspace_id}/{document_id}/content.txt"
                    logger.info(f"Processing document {document_id} from {s3_key}")

                    try:
                        # 파일 크기 정보 가져오기
                        head_response = self.s3_client.head_object(
                            Bucket=self.bucket_name,
                            Key=s3_key.lstrip('/')
                        )
                        total_size = head_response['ContentLength']
                        # S3에서 파일 읽기
                        response = self.s3_client.get_object(
                            Bucket=self.bucket_name,
                            Key=s3_key.lstrip('/')
                        )

                        content = ""
                        byte_count = 0
                        for line in self.process_large_file(response):
                            line_bytes = (line + "\n").encode('utf-8')
                            if byte_count + len(line_bytes) > self.MAX_CHARS:
                                logger.info(f"Document {document_id} truncated at {byte_count} bytes")
                                break
                            content += line + "\n"
                            byte_count += len(line_bytes)

                        doc_obj = Document(
                            page_content=content,
                            metadata={
                                'workspace_id': workspace_id,
                                'document_id': document_id,
                                'source': s3_key,
                                'original_size_bytes': total_size,
                                'read_size_bytes': min(byte_count, self.MAX_CHARS),
                                'read_size_chars': len(content),
                                'truncated': byte_count >= self.MAX_CHARS
                            }
                        )
                        result_docs.append(doc_obj)
                    except Exception as e:
                        logger.error(f"Error reading from S3: {str(e)}")
                        continue

            except Exception as e:
                logger.error(f"Error processing document {doc.get('document_id', '')}: {str(e)}")
                continue

        return result_docs

    def prepare_chunks_for_ragas(self, documents: List[Dict], max_chunks: int = None) -> List[Document]:
        """
        문서의 청크들을 RAGAS 평가에 적합한 형식으로 변환
        Args:
            documents: 평가할 문서 리스트
            max_chunks: 문서당 최대로 읽어들일 청크 수 (None인 경우 모든 청크 읽기)
        """
        result_chunks = []
        total_chunks_processed = 0

        for idx, doc in enumerate(documents, start=1):
            try:
                workspace_id = doc["workspace_id"]
                document_id = doc["document_id"]

                if workspace_id and document_id:
                    # 청크 디렉토리 경로
                    chunks_prefix = f"{workspace_id}/{document_id}/chunks/"
                    logger.info(f"Listing chunks for document {document_id} from {chunks_prefix}")

                    try:
                        # S3에서 청크 파일 목록 가져오기
                        paginator = self.s3_client.get_paginator('list_objects_v2')
                        chunk_files = []

                        for page in paginator.paginate(
                                Bucket=self.bucket_name,
                                Prefix=chunks_prefix
                        ):
                            if 'Contents' in page:
                                chunk_files.extend(page['Contents'])

                        if not chunk_files:
                            logger.warning(f"No chunks found for document {document_id}")
                            continue

                        # 청크 파일들 정렬 (이름 기준)
                        chunk_files.sort(key=lambda x: x['Key'])

                        # max_chunks 적용
                        if max_chunks is not None:
                            chunk_files = chunk_files[:max_chunks]
                            logger.info(f"Limited to {max_chunks} chunks for document {document_id}")

                        # 각 청크 파일 처리
                        for chunk_file in chunk_files:
                            chunk_key = chunk_file['Key']
                            chunk_id = os.path.splitext(os.path.basename(chunk_key))[0]

                            try:
                                # 청크 파일 크기 정보 가져오기
                                head_response = self.s3_client.head_object(
                                    Bucket=self.bucket_name,
                                    Key=chunk_key
                                )
                                total_size = head_response['ContentLength']

                                # 청크 파일 읽기
                                response = self.s3_client.get_object(
                                    Bucket=self.bucket_name,
                                    Key=chunk_key
                                )

                                content = ""
                                byte_count = 0
                                for line in self.process_large_file(response):
                                    line_bytes = (line + "\n").encode('utf-8')
                                    if byte_count + len(line_bytes) > self.MAX_CHARS:
                                        logger.info(f"Chunk {chunk_id} truncated at {byte_count} bytes")
                                        break
                                    content += line + "\n"
                                    byte_count += len(line_bytes)

                                chunk_obj = Document(
                                    page_content=content,
                                    metadata={
                                        'workspace_id': workspace_id,
                                        'document_id': document_id,
                                        'chunk_id': chunk_id,
                                        'source': chunk_key,
                                        'original_size_bytes': total_size,
                                        'read_size_bytes': min(byte_count, self.MAX_CHARS),
                                        'read_size_chars': len(content),
                                        'truncated': byte_count >= self.MAX_CHARS
                                    }
                                )
                                result_chunks.append(chunk_obj)
                                total_chunks_processed += 1

                            except Exception as e:
                                logger.error(f"Error reading chunk {chunk_id}: {str(e)}")
                                continue

                    except Exception as e:
                        logger.error(f"Error listing chunks: {str(e)}")
                        continue

            except Exception as e:
                logger.error(f"Error processing document {doc.get('document_id', '')}: {str(e)}")
                continue

        # 청크 ID로 정렬
        result_chunks.sort(key=lambda x: x.metadata['chunk_id'])

        logger.info(f"Prepared {total_chunks_processed} chunks from {len(documents)} documents "
                    f"(max_chunks per document: {max_chunks if max_chunks is not None else 'unlimited'})")
        return result_chunks

    def generate_pdf_report(self, evaluation_data_df: pd.DataFrame, results: EvaluationResult, filename: str, workspace_name: str):
        font_path = os.path.join(os.path.dirname(__file__), "../fonts/Nanum_Gothic/NanumGothic-Regular.ttf")
        font_name = "NanumGothic"
        pdfmetrics.registerFont(TTFont(font_name, font_path))

        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(name='Korean', fontName=font_name, fontSize=10, leading=14))
        styles.add(ParagraphStyle(name='Korean-Title', fontName=font_name, fontSize=14, leading=18, spaceAfter=10))
        styles.add(ParagraphStyle(name='Korean-Small', fontName=font_name, fontSize=9, leading=12))

        doc = SimpleDocTemplate(
            filename.replace(".xlsx", ".pdf"),
            pagesize=landscape(A4),
            rightMargin=20,
            leftMargin=20,
            topMargin=20,
            bottomMargin=20
        )

        elements = []
        # elements.append(Paragraph("📊 RAGAS 평가 보고서", styles["Title-Big"]))
        elements.append(Paragraph(f"📊 RAGAS 평가 보고서 - {workspace_name}", styles["Korean-Title"]))
        elements.append(Spacer(1, 12))

        # 지표 설명
        metric_desc = {
            "faithfulness": "응답이 검색된 문서 컨텍스트에 기반하고 있는 정도",
            "answer_relevancy": "응답이 질문과 얼마나 연관성이 있는지에 대한 지표",
            "context_recall": "응답에 필요한 정보가 문서 컨텍스트에 얼마나 포함되어 있는지 측정",
            "context_precision": "문서 컨텍스트에 포함된 정보 중 응답에 실제로 사용된 정보의 비율",
            "answer_correctness": "응답이 기준 정답과 얼마나 일치하는지 측정"
        }

        metric_names = []
        metric_scores = []
        aggregated_results = self.aggregate_ragas_evaluation_scores(results)
        for metric, desc in metric_desc.items():
            # score = getattr(results, metric, None)
            score = aggregated_results.get(metric, None)
            score_str = f"{score:.3f}" if score is not None else "N/A"
            elements.append(Paragraph(f"<b>{metric}</b>: {score_str} – {desc}", styles["Korean-Small"]))
            if score is not None:
                metric_names.append(metric)
                metric_scores.append(score)

        elements.append(Spacer(1, 16))

        # 📊 Metric Score Bar Chart
        drawing = Drawing(500, 220)
        chart = VerticalBarChart()
        chart.x = 50
        chart.y = 50
        chart.height = 120
        chart.width = 400
        chart.data = [metric_scores]
        chart.categoryAxis.categoryNames = metric_names
        chart.valueAxis.valueMin = 0.0
        chart.valueAxis.valueMax = 1.0
        chart.valueAxis.valueStep = 0.1
        chart.barWidth = 20
        chart.groupSpacing = 10
        chart.barSpacing = 5
        drawing.add(chart)
        drawing.add(String(180, 190, "RAGAS 평가 점수", fontName=font_name, fontSize=12))
        elements.append(drawing)

        elements.append(Spacer(1, 24))
        # elements.append(Paragraph("📋 Sample QA (Top 10)", styles["Title-Big"]))
        elements.append(Paragraph("📋 샘플 질문/응답 10건", styles["Korean-Title"]))

        # 셀 내 줄바꿈을 위해 Paragraph 사용
        def para(text):
            return Paragraph(text.replace('\n', '<br/>'), styles["Korean-Small"])

        # table_data = [["#", "질문", "모델 응답", "기준 정답"]]
        table_data = [[
            Paragraph("#", styles["Korean"]),
            Paragraph("질문", styles["Korean"]),
            Paragraph("모델 응답", styles["Korean"]),
            Paragraph("기준 정답", styles["Korean"])
        ]]
        for i, row in evaluation_data_df.head(10).iterrows():
            table_data.append([
                str(i + 1),
                para(row["user_input"][:500]),
                para(row["response"][:500]),
                para(row["reference"][:500])
            ])
        qa_table = Table(table_data, repeatRows=1, colWidths=[30, 200, 250, 250])
        qa_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.black),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))

        elements.append(qa_table)
        doc.build(elements)
        # print(f"✅ PDF report saved: {filename.replace('.xlsx', '.pdf')}")
        print(f"✅ 한글 PDF 리포트가 저장되었습니다: {filename.replace('.xlsx', '.pdf')}")

    def evaluate_documents(self):
        """문서들에 대한 RAGAS 평가 수행"""

        # Document를 얻어 오기
        response = list_documents(self.workspace_id, "file")
        if not response or "items" not in response:
            logger.warning("No documents found for evaluation")
            return None
        documents = response["items"]
        workspace_name = get_workspace(self.workspace_id).get("name", "unknown-workspace")
        try:
            # 문서 준비
            logger.info("Preparing documents for evaluation...")
            if self.use_chunks:
                prepared_docs = self.prepare_chunks_for_ragas(documents, self.max_chunks)
            else:
                prepared_docs = self.prepare_documents_for_ragas(documents)

            if not prepared_docs:
                logger.warning("No documents prepared for evaluation")
                return None

            # 질문-답변 쌍 생성
            logger.info(f"Generating {self.num_questions} questions per chunk...")
            evaluation_data = self.qa_generator.generate_datasets_parallel(
                prepared_docs,
                num_questions=2 if self.use_chunks else 5   # Chunk 사용 시: 2, 문서 전체 사용 시: 5
            )
            evaluation_data_df = pd.DataFrame(evaluation_data)

            # 현재 시간을 파일명에 포함
            timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            filename = f'ragas-eval-{timestamp}-{workspace_name}-{self.workspace_id}.xlsx'
            xls_file_created = False
            try:
                with pd.ExcelWriter(filename, engine='openpyxl', mode='w') as writer:
                    evaluation_data_df.to_excel(writer, sheet_name='RAGAS Datasets', index=False, freeze_panes=(1, 0))
                    # 데이터 연결 및 자동 업데이트 비활성화
                    writer.book.calculation.calcMode = 'manual'
                xls_file_created = True
            except Exception as e:
                logger.warning(f"Continuing after failing to save evaluation data to Excel: {filename}. str({e}")
                # Keep going!

            def format_contexts(contexts, max_length=50):
                """contexts 배열을 가독성 좋게 포맷팅"""
                if isinstance(contexts, list):
                    truncated = [
                        (str(item)[:max_length] + '...' if len(str(item)) > max_length else str(item))
                        for item in contexts
                    ]
                    return '\n'.join([f"[{i+1}] {text}" for i, text in enumerate(truncated)])
                return str(contexts)

            # contexts 컬럼의 내용을 처리한 새로운 DataFrame 생성
            df_formatted = evaluation_data_df.drop("workspace_id", axis=1).drop("document_id", axis=1).copy()
            df_formatted['source_contexts'] = df_formatted['source_contexts'].apply(lambda x: format_contexts(x, max_length=50))
            df_formatted['retrieved_contexts'] = df_formatted['retrieved_contexts'].apply(lambda x: format_contexts(x, max_length=50))

            # tabulate로 테이블 출력
            table = tabulate(df_formatted,
                             headers=df_formatted.columns,
                             tablefmt='grid',
                             showindex=True,
                             maxcolwidths=40)

            logger.info(f"Evaluation Dataset:\n{table}")

            if not evaluation_data:
                logger.error("No evaluation data generated")
                return None

            # DataFrame을 Dataset으로 변환
            logger.info("Creating evaluation Dataset...")
            eval_dataset = Dataset.from_pandas(evaluation_data_df)
            logger.info(f"\nDataset Info:\n{eval_dataset}")
            logger.info(f"\nDataset Features:\n{eval_dataset.features}")
            logger.info(f"\nDataset Shape: {eval_dataset.shape}")

            # RAGAS 평가 수행
            logger.info("Performing RAGAS evaluation...")
            results = evaluate(
                eval_dataset,
                metrics=self.metrics
            )

            ##############################
            # 엑셀 파일 저장
            ##############################
            if xls_file_created:
                try:
                    # 엑셀 파일 다시 열기
                    wb = load_workbook(filename)

                    # 시트 1: 지표 설명
                    explanation_sheet_name = "Metric Definitions"
                    explanations = [
                        ["Metric", "Description (Korean)", "Description (English)"],
                        ["faithfulness", "응답이 retrieved context에 기반하고 있는 정도", "How well the answer is grounded in the retrieved context"],
                        ["answer_relevancy", "응답이 질문과 얼마나 관련되어 있는지", "How relevant the answer is to the original question"],
                        ["context_recall", "응답에 필요한 정보가 context에 얼마나 포함되어 있는지", "How well the context includes all necessary info for the answer"],
                        ["context_precision", "context에 포함된 정보 중 응답에 실제로 사용된 정보의 비율", "How much of the context was actually used in the answer"],
                        ["answer_correctness", "응답이 reference (정답)와 얼마나 일치하는지", "How closely the answer matches the reference answer"]
                    ]
                    ws: Worksheet = wb.create_sheet(title=explanation_sheet_name)
                    for row in explanations:
                        ws.append(row)

                    # 시트 2: 메트릭 평균 요약
                    summary_sheet = wb.create_sheet(title="Evaluation Summary")
                    summary_sheet.append(["Metric", "Mean Score"])
                    for metric, score_list in results._scores_dict.items():
                        avg_score = sum(score_list) / len(score_list) if score_list else 0
                        summary_sheet.append([metric, round(avg_score, 4)])
                    wb.save(filename)
                except Exception as e:
                    logger.warning(f"Continuing after failing to save evaluation summary to Excel: {filename}. str({e})")

            ##############################
            # PDF 파일 저장
            ##############################
            # PDF로 저장
            try:
                self.generate_pdf_report(evaluation_data_df, results, filename, workspace_name)
            except Exception as e:
                logger.warning(f"Continuing after failing to save evaluation summary to PDF: {filename}. str({e})")

            return {
                'ragas_results': results,
                'evaluation_data': evaluation_data,
                'prepared_docs': prepared_docs
            }

        except Exception as e:
            logger.error(f"Error during evaluation: {str(e)}")
            return None

    def aggregate_ragas_evaluation_scores(self, results: EvaluationResult, show_details: bool = False):
        """
        RAGAS 평가 결과의 모든 스코어를 집계하여 평균값을 반환
        """
        if not hasattr(results, '_scores_dict'):
            logger.warning("No scores dictionary found in RAGAS results")
            return None

        # 모든 메트릭에 대한 집계 결과를 저장할 딕셔너리
        aggregated_scores = {}

        # _scores_dict에서 각 메트릭별로 모든 스코어의 평균 계산
        for metric, scores in results._scores_dict.items():
            if scores:  # scores가 비어있지 않은 경우
                avg_score = sum(scores) / len(scores)
                aggregated_scores[metric] = avg_score

                # 추가적인 통계 정보 (선택적)
                min_score = min(scores)
                max_score = max(scores)
                logger.debug(f"{metric} - Mean: {avg_score:.3f}, Min: {min_score:.3f}, Max: {max_score:.3f}")

        # 상세 결과를 보고 싶다면 (선택적)
        if show_details:
            print("\n=== RAGAS Evaluation Results (Detailed) ===")
            for metric, scores in results._scores_dict.items():
                print(f"\n{metric}:")
                for i, score in enumerate(scores):
                    print(f"  Sample {i+1}: {score:.3f}")
            print("=========================================")

        return aggregated_scores

    def print_evaluation_results(self, results):
        """평가 결과 출력"""
        if results is None:
            logger.warning("No evaluation results available")
            return

        ragas_results: EvaluationResult = results.get('ragas_results')
        if ragas_results is None:
            logger.warning("No RAGAS results available")
            return

        # 지표 설명 출력
        print("\n=== RAGAS Metric Definitions (지표 설명) ===")
        print("• faithfulness        : 응답이 retrieved context에 기반하고 있는 정도")
        print("                        → How well the answer is grounded in the retrieved context")
        print("• answer_relevancy    : 응답이 질문과 얼마나 관련되어 있는지")
        print("                        → How relevant the answer is to the original question")
        print("• context_recall      : 응답에 필요한 정보가 context에 얼마나 포함되어 있는지")
        print("                        → How well the context includes all necessary info for the answer")
        print("• context_precision   : context에 포함된 정보 중 응답에 실제로 사용된 정보의 비율")
        print("                        → How much of the context was actually used in the answer")
        print("• answer_correctness  : 응답이 reference (정답)와 얼마나 일치하는지")
        print("                        → How closely the answer matches the reference answer")
        print("==============================================\n")

        print("\n=== RAGAS Evaluation Results (Aggregated) ===")
        aggregated_results = self.aggregate_ragas_evaluation_scores(ragas_results)
        if aggregated_results:
            for metric_name, score in aggregated_results.items():
                print(f"{metric_name}: {score:.3f}")
        else:
            print("No aggregated results available")
        print("=========================================")

