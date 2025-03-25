import json
import os
import sys
here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/lambda/python-sdk/python")
sys.path.append(here + "/../../src/lambda/model-interfaces/langchain/functions/request-handler")
sys.path.append(here + "/../../book/notebooks")
import logging
from datetime import datetime
import uuid
import warnings
warnings.filterwarnings('ignore')

import dotenv
dotenv.load_dotenv()

from genai_core.registry import registry
from custom_app_core.registry import registry as custom_app_adapter_registry
from genai_core.workspaces import get_workspace
from aws_lambda_powertools import Logger
import adapters  # (중요) noqa: F401 Needed to register the adapters
import custom_app_adapters  # (중요) noqa: F401 Needed to register the custom app adapters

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
    application_id = data.get("applicationId", None)
    application_name = data.get("applicationName", None)
    if not session_id:
        session_id = str(uuid.uuid4())

    application_id = data.get("applicationId", None)
    application_name = data.get("applicationName", None)

    if application_id:
        logger.info(f"Application ID: {application_id}")
    if application_name:
        logger.info(f"Application Name: {application_name}")

    # custom_app_adapter = None
    # if application_id and application_name:
    #     custom_app_adapter = custom_app_adapter_registry.get_adapter(f"application.{application_name}")
    #
    # if not custom_app_adapter:
    #     adapter = registry.get_adapter(f"{provider}.{model_id}")
    #
    #     adapter.on_llm_new_token = lambda *args, **kwargs: on_llm_new_token(
    #         user_id, session_id, *args, **kwargs
    #     )
    #
    #     model = adapter(
    #         model_id=model_id,
    #         mode=mode,
    #         session_id=session_id,
    #         user_id=user_id,
    #         model_kwargs=data.get("modelKwargs", {}))
    #
    #     response = model.run(
    #         prompt=prompt,
    #         workspace_id=workspace_id,
    #         user_groups=user_groups,
    #         images=images,
    #         documents=documents,
    #         videos=videos,
    #         system_prompts=system_prompts,
    #         advanced_rag=advanced_rag,
    #     )
    #
    #     logger.debug(f"Model adapter response: {response}")
    #
    #     return response
    # else:
    #     logger.info(f"Custom app adapter called for: {application_name}")
    #     custom_app_adapter_runner = custom_app_adapter(
    #         user_id=user_id,
    #         user_groups=user_groups,
    #         disable_streaming=False,
    #         model_kwargs=data.get("modelKwargs", {})
    #     )
    #     response = custom_app_adapter_runner.run(prompt)
    #     logger.info(f"Custom application adapter response: {response}")
    #     print(response)

    adapter = None

    if application_id and application_name:
        try:
            adapter = registry.get_adapter(f"application.{application_name}")
        except Exception as e:
            logger.info(f"Application adapter for {application_name} not found and fallback to model adapter: {str(e)}")

    if not adapter:
        adapter = registry.get_adapter(f"{provider}.{model_id}")

    adapter.on_llm_new_token = lambda *args, **kwargs: on_llm_new_token(
        user_id, session_id, *args, **kwargs
    )

    model = adapter(
        model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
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
        advanced_rag=advanced_rag,
    )

    logger.info(f"Model adapter response: {response}")
    content = response.get("content").replace('\\n', '\n')
    print(f"\n{content}")
    # print(json.loads('"{}"'.format(content)))

    return response

def perform_agent(query, workspace_id):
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
        "userId": "74d83dec-0011-7030-d1cb-dbe541127889",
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
            "advancedRag": advanced_rag,
            "applicationId": "agent-test",      # Dummy
            "applicationName": "전자공시 에이전트 애플리케이션"
        }
    }
    handle_run(detail)


if __name__ == '__main__':
    # 에이전트 테스트
    # perform_agent("안녕하세요.", None)
    perform_agent("우리은행의 2024년 재무 정보를 조회해 주세요.", None)
