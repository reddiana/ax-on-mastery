import os
from langchain_openai import ChatOpenAI
from adapters.base import ModelAdapter
from genai_core.registry import registry


class GPTAdapter(ModelAdapter):
    def __init__(self, model_id, *args, **kwargs):
        self.model_id = model_id

        super().__init__(*args, **kwargs)

    def get_llm(self, model_kwargs={}):
        if not os.environ.get("OPENAI_API_KEY"):
            raise Exception("OPENAI_API_KEY must be set in the environment")

        params = {}
        if "streaming" in model_kwargs:
            params["streaming"] = model_kwargs["streaming"]
        if "temperature" in model_kwargs:
            params["temperature"] = model_kwargs["temperature"]
        if "maxTokens" in model_kwargs:
            params["max_tokens"] = model_kwargs["maxTokens"]

        return ChatOpenAI(
            model_name=self.model_id, callbacks=[self.callback_handler], **params
        )


# Register the adapter
registry.register(r"^openai*", GPTAdapter)

if __name__ == '__main__':
    import sys

    here = os.path.dirname(__file__)
    sys.path.append(here + "/../../../../../../lib/chatbot-api/functions/api-handler")
    sys.path.append(
        here + "/../../../../../../lib/model-interfaces/langchain/functions/"
        "request-handler"
    )
    sys.path.append(here + "/../../../../../../lib/shared/layers/python-sdk/python")

    os.environ["AWS_REGION"] = "us-east-1"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    os.environ["DOCUMENTS_TABLE_NAME"] = "DocumentTableName"
    os.environ["SESSIONS_TABLE_NAME"] = "SessionsTableName"
    os.environ["SESSIONS_BY_USER_ID_INDEX_NAME"] = "index"
    os.environ["PROCESSING_BUCKET_NAME"] = "Bucket"

    print("Hello, ChatGPT!")
    adapter = registry.get_adapter("openai.gpt-4o")
    model = adapter(
        model_id="gpt-4o", mode="chain", session_id="session",
        user_id="user", model_kwargs={}
    )
    print(f"Model get_llm: {model.get_llm()}")

    prompt = model.get_prompt().format(input="Hello, ChatGPT", chat_history="")
    print(f"Model get_prompt: {prompt}")

    model.run(prompt)
