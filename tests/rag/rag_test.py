import os
import sys

import dotenv
dotenv.load_dotenv()

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")
import logging
from datetime import datetime
import uuid
import warnings
warnings.filterwarnings('ignore')

from genai_core.registry import registry
from genai_core.workspaces import get_workspace
from aws_lambda_powertools import Logger
import adapters  # (중요) noqa: F401 Needed to register the adapters

logger = Logger()
logging.getLogger("langchain_core.callbacks.manager").setLevel(logging.ERROR)

from datetime import datetime
import pytz

# DynamoDB 시간 저장 및 조회 타임존 이슈 Workaround
# 백엔드 환경에는 영향 없음
# KST = pytz.timezone('Asia/Seoul')
UTC = pytz.UTC
current_time = datetime.now(UTC)


def on_llm_new_token(user_id, session_id, *args, **kwargs) -> None:
    """LLM 스트리밍 토큰을 처리하는 콜백"""
    logger.debug("Streaming is disabled, ignoring token")
    return

def handle_run(detail):
    user_id = detail["userId"]
    user_groups = detail["userGroups"]
    data = detail["data"]
    provider = data["provider"]
    model_id = data["modelName"]
    mode = data["mode"]
    prompt = data["text"]
    workspace_id = data.get("workspaceId", None)
    session_id = data.get("sessionId")
    images = data.get("images", [])
    documents = data.get("documents", [])
    videos = data.get("videos", [])
    system_prompts = detail.get("systemPrompts", {})
    advanced_rag = data.get("advancedRag", False)
    if not session_id:
        session_id = str(uuid.uuid4())

    adapter = registry.get_adapter(f"{provider}.{model_id}")

    adapter.on_llm_new_token = lambda *args, **kwargs: on_llm_new_token(
        user_id, session_id, *args, **kwargs
    )
    # adapter.on_chain_end = lambda *args, **kwargs: on_chain_end(
    #     user_id, session_id, *args, **kwargs
    # )

    model = adapter(
        model_id=model_id,
        mode=mode,
        session_id=session_id,
        user_id=user_id,
        model_kwargs=data.get("modelKwargs", {}),
    )

    response = model.run(
        prompt=prompt,
        workspace_id=workspace_id,
        user_groups=user_groups,
        images=images,
        documents=documents,
        videos=videos,
        system_prompts=system_prompts,
        advanced_rag=advanced_rag
    )

    # logger.debug(response)

    print(f"사용자 질의: {prompt}\n")
    print(f"모델 ID: {model_id}\n")
    print(f"워크스페이스 ID: {workspace_id}\n")
    print(f"답변: {response['content']}")

def perform_rag(query, workspace_id):
    advanced_rag = False
    if workspace_id:
        workspace = get_workspace(workspace_id)
        if workspace:
            advanced_rag = workspace.get("advanced_rag", False)
    detail = {
        "action": "run",
        "modelInterface": "langchain",
        "direction": "IN",
        "timestamp": str(int(datetime.now().timestamp())),  # 현재 시간의 타임스탬프
        "userId": os.environ.get("AXOM_USER_ID", ""),
        "userGroups": ["admin"],
        "data": {
            "modelName": "anthropic.claude-3-5-sonnet-20241022-v2:0",
            "provider": "bedrock",
            # "sessionId": "aa5d7f3e-f889-43bc-8130-949276397e6f",
            "images": [],
            "documents": [],
            "videos": [],
            "workspaceId": workspace_id,
            "modelKwargs": {
                "streaming": True,
                "maxTokens": 4096,
                "temperature": 0.1,
                "topP": 0.9,
                "seed": 0
            },
            "text": query,
            "mode": "chain",
            "advancedRag": advanced_rag
        }
    }
    handle_run(detail)


if __name__ == '__main__':
    # # 고급 RAG 활성화 워크스페이스
    # workspace_id = "8e446443-32f0-4dfd-af20-e4bdf5bf0156"   # 은행상품-v1-titan-ko-reranker-사용자정의로더
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", workspace_id)
    # # 고급 RAG 비활성화 워크스페이스
    # workspace_id = "7dec5354-c4b6-4b89-a032-c568d62d6b2b"   # 은행상품-v1
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", workspace_id)

    # # 하이브리드 Off, 크로스인코더 Off, 고급 RAG Off
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", "d248b4d7-1221-4898-bf15-192586c126cb")

    # # 하이브리드 On, 크로스인코더 Off, 고급 RAG Off
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", "451363e9-ff84-4e68-86d7-13a40c35c06f")

    # # 하이브리드 On, 크로스인코더 On, 고급 RAG Off
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", "a4dc14f4-d48e-4ad6-815f-c7167fe84fb9")

    # 하이브리드 On, 크로스인코더 On, 고급 RAG On
    perform_rag("장병들을 위한 상품을 소개해 주세요.", "d248b4d7-1221-4898-bf15-192586c126cb")

    # # 하이브리드 On, 크로스인코더 On, 고급 RAG On, 커스텀 로더
    # perform_rag("장병들을 위한 상품을 소개해 주세요.", "a94d0180-8de5-441c-a937-50f27f3ab56a")
