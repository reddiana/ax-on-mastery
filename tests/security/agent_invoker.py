import re
from typing import Optional
from langgraph.graph import Graph

# 재무 정보 분석 요청 패턴 감지 함수
def is_financial_analysis_request(prompt: str) -> tuple[bool, Optional[dict]]:
    # 정규표현식 패턴
    pattern = r"(.*?)의\s+(\d{4})년?\s*재무\s*정보를?\s*(조회|분석|확인|살펴)?해줘"
    match = re.search(pattern, prompt)

    if match:
        return True, {
            "company": match.group(1),
            "year": match.group(2)
        }
    return False, None

def handle_run(record):
    user_id = record["userId"]
    user_groups = record["userGroups"]
    data = record["data"]
    provider = data["provider"]
    model_id = data["modelName"]
    mode = data["mode"]
    prompt = data["text"]
    workspace_id = data.get("workspaceId", None)
    session_id = data.get("sessionId")
    images = data.get("images", [])
    documents = data.get("documents", [])
    videos = data.get("videos", [])
    system_prompts = record.get("systemPrompts", {})
    advanced_rag = False

    # 재무 정보 분석 요청 확인
    is_financial_request, financial_params = is_financial_analysis_request(prompt)

    if is_financial_request:
        # 재무 정보 분석 에이전트 실행
        try:
            graph = create_graph()  # 위에서 정의한 LangGraph 생성 함수

            initial_state = AgentState(
                messages=[
                    HumanMessage(content=prompt)
                ],
                corp_code="",
                financial_data={}
            )

            final_state = graph.invoke(initial_state)

            # 결과 전송
            send_to_client({
                "type": "text",
                "action": ChatbotAction.FINAL_RESPONSE.value,
                "timestamp": str(int(round(datetime.now().timestamp()))),
                "userId": user_id,
                "userGroups": user_groups,
                "data": final_state["messages"][-1].content,
            })
            return

    # 기존 일반 요청 처리 로직
    if workspace_id:
        workspace = get_workspace(workspace_id)
        if workspace:
            advanced_rag = workspace.get("advanced_rag", False)
    if not session_id:
        session_id = str(uuid.uuid4())

    adapter = registry.get_adapter(f"{provider}.{model_id}")

    adapter.on_llm_new_token = lambda *args, **kwargs: on_llm_new_token(
        user_id, session_id, *args, **kwargs
    )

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
        advanced_rag=advanced_rag,
    )

    logger.debug(response)

    send_to_client(
        {
            "type": "text",
            "action": ChatbotAction.FINAL_RESPONSE.value,
            "timestamp": str(int(round(datetime.now().timestamp()))),
            "userId": user_id,
            "userGroups": user_groups,
            "data": response,
        }
    )
