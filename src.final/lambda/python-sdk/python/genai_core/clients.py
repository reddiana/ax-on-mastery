import os
import boto3
import openai
import genai_core.types
import genai_core.parameters
from botocore.config import Config


sts_client = boto3.client("sts")

# (2025-03-15) KSH: LangSmith API Key를 환경 변수에 설정
def _ensure_langsmith_key():
    """LANGSMITH_API_KEY가 환경 변수에 없을 경우에만 설정"""
    # if (os.environ.get("LANGSMITH_TRACING", "").lower() == "true" and
    if "LANGSMITH_API_KEY" not in os.environ:
        try:
            langsmith_key = genai_core.parameters.get_external_api_key("LANGSMITH_API_KEY")
            if langsmith_key:
                # LangSmit client 테스트
                import langsmith as ls
                client = ls.Client(
                    api_key=langsmith_key,
                    api_url=os.environ.get("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
                )

                # Print langsmith_key first and last characters for debugging if length > 8
                print_length = len(langsmith_key)
                if print_length > 8:
                    print(f"Setting LANGSMITH_API_KEY from external secrets manager: {langsmith_key[:4]}****{langsmith_key[-4:]}")
                else:
                    print(f"Setting LANGSMITH_API_KEY from external secrets manager: {langsmith_key}")
                # Override LANGSMITH_TRACING to ensure it's true
                os.environ["LANGSMITH_TRACING"] = "true"
                os.environ["LANGSMITH_API_KEY"] = langsmith_key
        except Exception as e:
            print(f"Error setting LANGSMITH_API_KEY: {str(e)}")

def get_openai_client():
    # (2025-10-19) KSH: LangSmith API Key 설정은 LangChain 라이브러리가 초기화된 이후에는 동적으로 설정되지 않으므로,
    # 아래에서 설정하여도 반영되지 않음.
    # TODO: 아래 라인은 삭제할 것
    # _ensure_langsmith_key()
    api_key = genai_core.parameters.get_external_api_key("OPENAI_API_KEY")
    if not api_key:
        return None

    openai.api_key = api_key

    return openai


def get_sagemaker_client():
    # (2025-10-19) KSH: LangSmith API Key 설정은 LangChain 라이브러리가 초기화된 이후에는 동적으로 설정되지 않으므로,
    # 아래에서 설정하여도 반영되지 않음.
    # TODO: 아래 라인은 삭제할 것
    # _ensure_langsmith_key()
    config = Config(retries={"max_attempts": 15, "mode": "adaptive"})

    client = boto3.client("sagemaker-runtime", config=config)

    return client


def get_bedrock_client(service_name="bedrock-runtime"):
    # (2025-10-19) KSH: LangSmith API Key 설정은 LangChain 라이브러리가 초기화된 이후에는 동적으로 설정되지 않으므로,
    # 아래에서 설정하여도 반영되지 않음.
    # TODO: 아래 라인은 삭제할 것
    # _ensure_langsmith_key()
    config = genai_core.parameters.get_config()
    bedrock_config = config.get("bedrock", {})
    bedrock_enabled = bedrock_config.get("enabled", False)
    if not bedrock_enabled:
        return None

    bedrock_config_data = {
        "service_name": service_name
    }
    region_name = bedrock_config.get("region")
    role_arn = bedrock_config.get("roleArn")

    # Config 객체 생성
    config = Config(
        # (2025-03-20 KSH: Need more connections for parallel dataset generation in RAGAS evaluation.
        max_pool_connections=50,        # 연결 풀 크기 설정
        retries={
            'max_attempts': 10,
            'mode': "standard"
        },   # 재시도 설정
        # connect_timeout=5,  # 선택적: 연결 타임아웃
        # read_timeout=60    # 선택적: 읽기 타임아웃
    )

    # Config 추가
    bedrock_config_data["config"] = config

    if region_name:
        bedrock_config_data["region_name"] = region_name

    if role_arn:
        assumed_role_object = sts_client.assume_role(
            RoleArn=role_arn,
            RoleSessionName="AssumedRoleSession",
        )

        credentials = assumed_role_object["Credentials"]
        bedrock_config_data["aws_access_key_id"] = credentials["AccessKeyId"]
        bedrock_config_data["aws_secret_access_key"] = credentials["SecretAccessKey"]
        bedrock_config_data["aws_session_token"] = credentials["SessionToken"]

    return boto3.client(**bedrock_config_data)

def get_lambda_client():
    # (2025-10-19) KSH: LangSmith API Key 설정은 LangChain 라이브러리가 초기화된 이후에는 동적으로 설정되지 않으므로,
    # 아래에서 설정하여도 반영되지 않음.
    # TODO: 아래 라인은 삭제할 것
    # _ensure_langsmith_key()
    config = Config(retries={"max_attempts": 15, "mode": "adaptive"})

    client = boto3.client("lambda", config=config)

    return client
