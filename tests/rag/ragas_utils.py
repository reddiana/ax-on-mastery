import warnings
# 방법 3: 패턴 매칭으로 langchain 관련 경고만 필터링
warnings.filterwarnings('ignore',
                        message='.*langchain.*',
                        category=DeprecationWarning)
warnings.filterwarnings('ignore', message='Importing chat models from langchain is deprecated.')
from ragas.dataset_schema import EvaluationResult
import os
import sys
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
from ragas.metrics import faithfulness, answer_relevancy, context_recall
from ragas.cost import get_token_usage_for_openai
from typing import List, Dict, Generator
import json

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Optional
from datasets import Dataset
from tabulate import tabulate

import dotenv
dotenv.load_dotenv()

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")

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

class QuestionAnswerGenerator:
    def __init__(
            self,
            bedrock_client,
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
                logger.info(f"Processing document {current_idx}/{total_docs} (ID: {doc.metadata.get('document_id', 'N/A')})")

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
            # (핵심 부분) 각 질문에 대한 답변, 벡터 스토어로부터 조회된 콘텍스트 문서, 기준 답변 (Reference 혹은 Ground Truth라고 부름)를 생성합니다.
            # 1. 질문에 대한 답변: 사용자가 RAG 시스템에 대해 응답을 요청하는 LLM이 생성한 답변, 여기서는 Amazon Bedrock Claude 3.5 Sonnet V2 사용
            # 2. 벡터 스토어 콘텍스트 문서: Workspace ID에 설정된 벡터 스토어 (주로 오픈서치)로부터 조회된 콘텍스트 문서, 1과 함께 반환됨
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
                    "source_contexts": [doc.page_content],          # 소스 콘텍스트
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
                logger.info(f"Document {current_idx}/{total_docs}: Generated {len(datasets)} datasets")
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
        stop=stop_after_attempt(20),
        wait=wait_exponential(multiplier=1, min=4, max=60),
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
    def __init__(self, workspace_id, s3_client, bucket_name, qa_generator=None, use_chunks=True, max_chunks=10):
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
        self.bucket_name = bucket_name
        self.qa_generator = qa_generator
        self.use_chunks = use_chunks
        self.max_chunks = max_chunks    # 위 use_chunks = True일 때만 의미가 있음
        self.metrics = [
            faithfulness,
            answer_relevancy,
            context_recall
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

    def evaluate_documents(self, documents: List[Dict], num_questions: int = 2):
        """문서들에 대한 RAGAS 평가 수행"""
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
            logger.info(f"Generating {num_questions} questions per chunk...")
            evaluation_data = self.qa_generator.generate_datasets_parallel(
                prepared_docs,
                num_questions=2 if self.use_chunks else 5   # Chunk 사용 시: 2, 문서 전체 사용 시: 5
            )
            evaluation_data_df = pd.DataFrame(evaluation_data)

            # 현재 시간을 파일명에 포함
            timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            filename = f'ragas-eval-{self.workspace_id}-{timestamp}.xlsx'
            evaluation_data_df.to_excel(
                filename,
                sheet_name='Evaluation Results',
                index=False
            )

            evaluation_data_df.to_excel(
                filename,
                sheet_name='Evaluation Results',
                index=True,
                freeze_panes=(1,0),
                engine='openpyxl'
            )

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

        # print("\n=== RAGAS Evaluation Results ===")
        # # try:
        # #     # EvaluationResult 객체를 딕셔너리로 변환
        # #     metrics_dict = ragas_results.dict()
        # #     for metric_name, score in metrics_dict.items():
        # #         print(f"{metric_name}: {score:.3f}")
        # # except Exception as e:
        # #     # 개별 메트릭 접근
        # #     metrics = ['context_precision', 'faithfulness', 'answer_relevancy', 'context_recall']
        # #     for metric in metrics:
        # #         if hasattr(ragas_results, metric):
        # #             score = getattr(ragas_results, metric)
        # #             print(f"{metric}: {score:.3f}")
        # scores_dict = ragas_results._scores_dict
        # # print(f"Context Recall: {ragas_results}")
        # print("===============================")

        # 사용 예시
        print("\n=== RAGAS Evaluation Results (Aggregated) ===")
        aggregated_results = self.aggregate_ragas_evaluation_scores(ragas_results)
        if aggregated_results:
            for metric_name, score in aggregated_results.items():
                print(f"{metric_name}: {score:.3f}")
        else:
            print("No aggregated results available")
        print("=========================================")


