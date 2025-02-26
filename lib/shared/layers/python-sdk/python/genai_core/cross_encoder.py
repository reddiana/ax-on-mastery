import os
import json
import genai_core.types
import genai_core.clients
import genai_core.parameters
from typing import List, Optional


SAGEMAKER_RAG_MODELS_ENDPOINT = os.environ.get("SAGEMAKER_RAG_MODELS_ENDPOINT")


def rank_passages(
    model: genai_core.types.CrossEncoderModel, input: str, passages: List[str]
):
    input = input[:10000]
    passages = passages[:1000]
    passages = list(map(lambda x: x[:10000], passages))

    if model.provider == "sagemaker":
        return _rank_passages_sagemaker(model, input, passages)

    raise genai_core.typesCommonError("Unknown provider")


def get_cross_encoder_models():
    config = genai_core.parameters.get_config()
    models = config["rag"]["crossEncoderModels"]

    if not SAGEMAKER_RAG_MODELS_ENDPOINT:
        models = list(filter(lambda x: x["provider"] != "sagemaker", models))

    return models


def get_cross_encoder_model(
    provider: str, name: str
) -> Optional[genai_core.types.CrossEncoderModel]:
    config = genai_core.parameters.get_config()
    models = config["rag"]["crossEncoderModels"]

    for model in models:
        if model["provider"] == provider and model["name"] == name:
            return genai_core.types.CrossEncoderModel(**model)

    return None


def _rank_passages_sagemaker(
    model: genai_core.types.CrossEncoderModel, input: str, passages: List[str]
):
    client = genai_core.clients.get_sagemaker_client()

    # TODO: For ko-reranker.
    # payload = json.dumps(
    #     {
    #         "inputs": [
    #             {"text": "나는 너를 싫어해", "text_pair": "나는 너를 사랑해"},
    #             {"text": "나는 너를 좋아해", "text_pair": "너에 대한 나의 감정은 사랑 일 수도 있어"}
    #         ]
    #     }
    # )

    response = client.invoke_endpoint(
        EndpointName=SAGEMAKER_RAG_MODELS_ENDPOINT,
        ContentType="application/json",
        Body=json.dumps(
            {
                "type": "cross-encoder",
                "model": model.name,
                "input": input,
                "passages": passages,
            }
        ),
    )

    ret_value = json.loads(response["Body"].read().decode())

    return ret_value

if __name__ == "__main__":
    models = get_cross_encoder_models()
    print(models)
    model = get_cross_encoder_model("sagemaker", "Dongjin-kr/ko-reranker")
    # model = get_cross_encoder_model("sagemaker", "cross-encoder/ms-marco-MiniLM-L-12-v2")
    print(model)
    passages = rank_passages(model, "프랑스의 수도", ["파리", "런던"])
    print(passages)
