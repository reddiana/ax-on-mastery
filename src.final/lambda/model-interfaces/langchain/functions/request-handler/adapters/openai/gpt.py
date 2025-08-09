import os
import uuid

from langchain_openai import ChatOpenAI
from adapters.base import ModelAdapter
from genai_core.registry import registry

import warnings
from langchain._api import LangChainDeprecationWarning

# LangChain deprecation warnings만 suppress
warnings.filterwarnings("ignore", category=LangChainDeprecationWarning)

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
    sys.path.append(here + "/../../../../../../python-sdk/python")
    # sys.path.append(
    #     here + "/../../../../../../lib/model-interfaces/langchain/functions/"
    #     "request-handler"
    # )
    # sys.path.append(here + "/../../../../../../lib/shared/layers/python-sdk/python")

    from dotenv import load_dotenv
    load_dotenv(dotenv_path=os.path.join(here, "../../../../../../../../.env"), override=True)

    # os.environ["AWS_REGION"] = "us-west-2"
    # os.environ["AWS_DEFAULT_REGION"] = "us-west-2"
    # os.environ["DOCUMENTS_TABLE_NAME"] = "DocumentTableName"
    # os.environ["SESSIONS_TABLE_NAME"] = "SessionsTableName"
    # os.environ["SESSIONS_BY_USER_ID_INDEX_NAME"] = "index"
    # os.environ["PROCESSING_BUCKET_NAME"] = "Bucket"

    model_provider = "openai"
    # model_id = "gpt-4o"
    model_id = "gpt-5"
    # user_input = "Hello, ChatGPT"
    user_input = "당신은 gpt-5입니까?"
    # Acquire a session ID with a unique identifier.
    session_id = str(uuid.uuid4())

    print("Hello, ChatGPT!")
    adapter = registry.get_adapter(f"{model_provider}.{model_id}")
    model = adapter(
        model_id=model_id,
        mode="chain",
        session_id=session_id,
        user_id="user",
        model_kwargs={}
    )
    print(f"Model get_llm: {model.get_llm()}")

    prompt = model.get_prompt().format(input=user_input, chat_history="")
    print(f"Model get_prompt: {prompt}")

    response = model.run(prompt)
    print(f"Model run: {response}")
