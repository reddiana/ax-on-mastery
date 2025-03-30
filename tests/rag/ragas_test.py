import warnings
warnings.filterwarnings('ignore')
warnings.filterwarnings('ignore',
                        message='.*langchain.*',
                        category=DeprecationWarning)
warnings.filterwarnings('ignore', message='Importing chat models from langchain is deprecated.')
import logging
import os
import sys
from ragas_utils import QuestionAnswerGenerator
from ragas_utils import DocumentEvaluator

import dotenv
dotenv.load_dotenv()

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def print_all_environment_variables():
    # Print all the environment variables with sorted keys
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")

def perform_ragas(workspace_id: str):
    # QuestionAnswerGenerator 초기화
    qa_generator = QuestionAnswerGenerator(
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

    # DocumentEvaluator 초기화
    evaluator = DocumentEvaluator(
        workspace_id=workspace_id,
        qa_generator=qa_generator,
        num_questions=2,
        use_chunks=True,
        max_chunks=10
    )
    results = evaluator.evaluate_documents()
    # 결과 출력
    evaluator.print_evaluation_results(results)

if __name__ == "__main__":
    print_all_environment_variables()

    ###########################################################################
    # (주의) 아래를 자신의 워크스페이스 ID 값으로 변경하세요.
    ###########################################################################

    # 은행상품-v1-기본: 시맨틱 검색 On, 하이브리드 검색 Off, 크로스인코더 Off, 고급 RAG Off, 커스텀 로더 Off
    perform_ragas(workspace_id="6fbeacfe-a252-4521-8928-638821d41549")

    # # 은행상품-v5-하이브리드검색-재순위화-쿼리확장-커스텀로더: 시맨틱 검색 On, 하이브리드 검색 On, 크로스인코더 On, 고급 RAG On, 커스텀 로더 On
    # perform_ragas(workspace_id="a94d0180-8de5-441c-a937-50f27f3ab56a")
