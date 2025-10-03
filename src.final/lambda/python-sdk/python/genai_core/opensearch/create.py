from aws_lambda_powertools import Logger
from .client import get_open_search_client

logger = Logger()


def create_workspace_index(workspace: dict):
    workspace_id = workspace["workspace_id"]
    index_name = workspace_id.replace("-", "")
    embeddings_model_dimensions = workspace["embeddings_model_dimensions"]

    # ------------------------------------------------------------

    # OpenSearch methods and engines
    # https://docs.opensearch.org/latest/field-types/supported-field-types/knn-methods-engines/

    engine = workspace.get("aoss_engine", "faiss")

    space_type = workspace.get("similarity_metric", "l2")

    m = workspace.get("m_value", 16)
    ef_construction = workspace.get("ef_construction", 100)
    ef_search = workspace.get("ef_search", 100)

    index = {
        "knn": True,
    }
    if engine == "nmslib":
        index["knn.algo_param.ef_search"] = ef_search

    parameters = {
        "ef_construction": ef_construction,
        "m": m,
    }
    if engine == "faiss":
        parameters["ef_search"] = ef_search

    # ------------------------------------------------------------

    client = get_open_search_client()

    index_body = {
        "settings": {
            "index": index
        },
        "mappings": {
            "properties": {
                "content_embeddings": {
                    "type": "knn_vector",
                    "dimension": int(embeddings_model_dimensions),
                    "method": {
                        "name": "hnsw",
                        "space_type": space_type,
                        "engine": engine,
                        "parameters": parameters,
                    },
                },
                "embeddings_model_provider": {"type": "keyword"},
                "embeddings_model_name": {"type": "keyword"},
                "embeddings_model_dimensions": {"type": "integer"},
                "chunk_id": {"type": "keyword"},
                "parent_chunk_id": {"type": "keyword"},
                "workspace_id": {"type": "keyword"},
                "document_id": {"type": "keyword"},
                "document_sub_id": {"type": "keyword"},
                "document_type": {"type": "keyword"},
                "document_sub_type": {"type": "keyword"},
                "path": {"type": "text"},
                "language": {"type": "keyword"},
                "title": {"type": "text"},
                "content": {"type": "text"},
                "content_complement": {"type": "text"},
                "metadata": {"type": "object"},
                "created_at": {
                    "type": "date",
                    "format": "yyyy-MM-dd HH:mm:ss||yyyy-MM-dd||epoch_millis",
                },
            }
        },
    }

    # Add content_complement_embeddings field if extract_metadata is enabled
    if workspace.get("extract_metadata", False):
        index_body["mappings"]["properties"]["content_complement_embeddings"] = {
            "type": "knn_vector",
            "dimension": int(embeddings_model_dimensions),
            "method": {
                "name": "hnsw",
                "space_type": space_type,
                "engine": engine,
                "parameters": parameters,
            },
        }

    """
    한국어의 경우 Nori 형태소 분석기 추가 사용
    아래와 같은 언어의 경우 추가 형태소 분석기 사용
    - chinese: smartcn
    - japanese: kuromoji
    
    AOSS 지원 플러그인
    - https://docs.aws.amazon.com/ko_kr/opensearch-service/latest/developerguide/serverless-genref.html
    """
    languages = workspace["languages"]
    if "korean" in workspace["languages"]:
        for field in ["content", "content_complement"]:
            index_body["mappings"]["properties"][field]["analyzer"] = "nori"

    response = client.indices.create(index_name, body=index_body)

    logger.info("Response for create_workspace_index", response=response)
