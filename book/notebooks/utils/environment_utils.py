# AWS 인증 확인
import os
from typing import Dict, Optional, List, Union
from getpass import getpass
import boto3


class AWSAuthManager:
    def __init__(self):
        self.session = None
        self.credentials = {}

    def check_auth(self):
        try:
            self.session = boto3.Session()
            sts = self.session.client('sts')
            response = sts.get_caller_identity()
            print("AWS authentication check succeeded: ", response)
            return True

        except Exception as e:
            print("AWS authentication check failed: ", str(e))
            return self.request_new_credentials()

    def request_new_credentials(self):
        try:
            self.credentials = {
                'aws_access_key_id': getpass("AWS_ACCESS_KEY_ID: "),
                'aws_secret_access_key': getpass("AWS_SECRET_ACCESS_KEY: "),
                'aws_session_token': getpass("AWS_SESSION_TOKEN: ")
            }

            # 환경 변수 설정
            for key, value in self.credentials.items():
                os.environ[key.upper()] = value

            # 새 세션 생성
            self.session = boto3.Session(**self.credentials)
            sts = self.session.client('sts')
            response = sts.get_caller_identity()
            print("AWS authentication re-check succeeded: ", response)
            return True

        except Exception as e:
            print("AWS authentication re-check failed: ", str(e))
            return False

# class AWSEnvironmentEnsurer:
#     def __init__(self):
#         self.config_parameter_name = None
#         self.workspaces_table_name = None
#         self.documents_table_name = None
#         self.sessions_table_name = None
#         self.api_keys_secrets_arn = None
#         self.sagemaker_rag_models_endpoint = None
#
#     def ensure_aws_environment(self, reset=False):
#         try:
#             if not reset and self.config_parameter_name in os.environ:
#                 print(f"Using existing configuration parameter name in AWS parameter store: {self.config_parameter_name}")
#                 self.config_parameter_name = os.environ[self.config_parameter_name]
#             else:
#                 self.config_parameter_name = input("Configuration parameter name in AWS parameter store: ")
#                 os.environ["CONFIG_PARAMETER_NAME"] = self.config_parameter_name
#                 print("CONFIG_PARAMETER_NAME set successfully: ", self.config_parameter_name)
#
#             if not reset and self.workspaces_table_name in os.environ:
#                 print(f"Using existing workspaces table name: {self.workspaces_table_name}")
#                 self.workspaces_table_name = os.environ[self.workspaces_table_name]
#             else:
#                 self.workspaces_table_name = input("Workspaces table name: ")
#                 os.environ["WORKSPACES_TABLE_NAME"] = self.workspaces_table_name
#                 print("WORKSPACES_TABLE_NAME set successfully: ", self.workspaces_table_name)
#
#             if not reset and self.documents_table_name in os.environ:
#                 print(f"Using existing documents table name: {self.documents_table_name}")
#                 self.documents_table_name = os.environ[self.documents_table_name]
#             else:
#                 self.documents_table_name = input("Documents table name: ")
#                 os.environ["DOCUMENTS_TABLE_NAME"] = self.documents_table_name
#                 print("DOCUMENTS_TABLE_NAME set successfully: ", self.documents_table_name)
#
#             if not reset and self.sessions_table_name in os.environ:
#                 print(f"Using existing sessions table name: {self.sessions_table_name}")
#                 self.sessions_table_name = os.environ[self.sessions_table_name]
#             else:
#                 self.sessions_table_name = input("Sessions table name: ")
#                 os.environ["SESSIONS_TABLE_NAME"] = self.sessions_table_name
#                 print("SESSIONS_TABLE_NAME set successfully: ", self.sessions_table_name)
#
#             if not reset and self.api_keys_secrets_arn in os.environ:
#                 print(f"Using existing API keys secrets ARN: {self.api_keys_secrets_arn}")
#                 self.api_keys_secrets_arn = os.environ[self.api_keys_secrets_arn]
#             else:
#                 self.api_keys_secrets_arn = input("API keys secrets ARN: ")
#                 os.environ["API_KEYS_SECRETS_ARN"] = self.api_keys_secrets_arn
#                 print("API_KEYS_SECRETS_ARN set successfully: ", self.api_keys_secrets_arn)
#
#             if not reset and self.sagemaker_rag_models_endpoint in os.environ:
#                 print(f"Using existing SageMaker RAG models endpoint: {self.sagemaker_rag_models_endpoint}")
#                 self.sagemaker_rag_models_endpoint = os.environ[self.sagemaker_rag_models_endpoint]
#             else:
#                 self.sagemaker_rag_models_endpoint = input("SageMaker RAG models endpoint: ")
#                 os.environ["SAGEMAKER_RAG_MODELS_ENDPOINT"] = self.sagemaker_rag_models_endpoint
#                 print("SAGEMAKER_RAG_MODELS_ENDPOINT set successfully: ", self.sagemaker_rag_models_endpoint)
#         except Exception as e:
#             print("AWS environment setting failed: ", str(e))

class AWSEnvironmentEnsurer:
    # 환경 변수 매핑 정의
    ENV_MAPPINGS = {
        "config_parameter_name": {
            "env_var": "CONFIG_PARAMETER_NAME",
            "prompt": "Configuration parameter name in AWS parameter store"
        },
        "workspaces_table_name": {
            "env_var": "WORKSPACES_TABLE_NAME",
            "prompt": "Workspaces table name"
        },
        "documents_table_name": {
            "env_var": "DOCUMENTS_TABLE_NAME",
            "prompt": "Documents table name"
        },
        "sessions_table_name": {
            "env_var": "SESSIONS_TABLE_NAME",
            "prompt": "Sessions table name"
        },
        "api_keys_secrets_arn": {
            "env_var": "API_KEYS_SECRETS_ARN",
            "prompt": "API keys secrets ARN"
        },
        "sagemaker_rag_models_endpoint": {
            "env_var": "SAGEMAKER_RAG_MODELS_ENDPOINT",
            "prompt": "SageMaker RAG models endpoint"
        },
        "workspace_id": {
            "env_var": "WORKSPACE_ID",
            "prompt": "Workspace ID to be used for source data retrieval"
        }
    }

    def __init__(self):
        # 클래스 속성 초기화
        for attr in self.ENV_MAPPINGS.keys():
            setattr(self, attr, None)

    def set_environment_variable(self, attr_name: str, mapping: Dict, reset: bool) -> None:
        """환경 변수 설정을 처리하는 헬퍼 메서드"""
        env_var = mapping["env_var"]

        if not reset and env_var in os.environ:
            value = os.environ[env_var]
            print(f"Using existing {attr_name}: {value}")
        else:
            value = input(f"{mapping['prompt']}: ")
            os.environ[env_var] = value
            print(f"{env_var} set successfully: {value}")

        setattr(self, attr_name, value)

    def ensure_aws_environment(self, reset: bool = False) -> None:
        """AWS 환경 변수 설정"""
        try:
            for attr_name, mapping in self.ENV_MAPPINGS.items():
                self.set_environment_variable(attr_name, mapping, reset)

            print("AWS environment setup completed successfully!")

        except Exception as e:
            print(f"AWS environment setting failed: {str(e)}")

    def get_current_config(self) -> Dict[str, Optional[str]]:
        """현재 설정된 환경 변수 값들을 반환"""
        return {
            attr: getattr(self, attr)
            for attr in self.ENV_MAPPINGS.keys()
        }

    def set_specific_environments(self, env_names: Union[str, List[str]], reset: bool = False) -> None:
        """
        특정 환경 변수만 설정하는 메서드

        Args:
            env_names: 설정할 환경 변수 이름 (문자열 또는 문자열 리스트)
            reset: 기존 환경 변수를 재설정할지 여부
        """
        try:
            # 단일 문자열인 경우 리스트로 변환
            if isinstance(env_names, str):
                env_names = [env_names]

            # 유효한 환경 변수 이름인지 확인
            invalid_names = [name for name in env_names if name not in self.ENV_MAPPINGS]
            if invalid_names:
                raise ValueError(f"Invalid environment names: {invalid_names}")

            # 지정된 환경 변수만 설정
            for env_name in env_names:
                mapping = self.ENV_MAPPINGS[env_name]
                self.set_environment_variable(env_name, mapping, reset)

            print(f"Successfully set environment variables: {env_names}")

        except Exception as e:
            print(f"Failed to set specific environments: {str(e)}")

    def get_specific_environment(self, env_names: Union[str, List[str]]) -> Dict[str, Optional[str]]:
        """
        특정 환경 변수의 현재 설정값만 반환

        Args:
            env_names: 조회할 환경 변수 이름 (문자열 또는 문자열 리스트)
        """
        if isinstance(env_names, str):
            env_names = [env_names]

        return {
            attr: getattr(self, attr)
            for attr in env_names
            if attr in self.ENV_MAPPINGS
        }

class WorkspaceIdEnsurer:
    def __init__(self):
        self.workspace_id = None

    def ensure_workspace_id(self, reset=False):
        try:
            if not reset and "WORKSPACE_ID" in os.environ:
                print(f"Using existing workspace ID: {os.environ['WORKSPACE_ID']}")
                self.workspace_id = os.environ['WORKSPACE_ID']
                return self.workspace_id
            else:
                self.workspace_id = input("Workspace ID: ")
                os.environ['WORKSPACE_ID'] = self.workspace_id
                print("Workspace ID set successfully: ", self.workspace_id)
                return self.workspace_id
        except Exception as e:
            print("Workspace ID setting failed: ", str(e))
            raise e

# 사용
# if __name__ == "__main__":
#     auth_manager = AWSAuthManager()
#     auth_manager.check_auth()
