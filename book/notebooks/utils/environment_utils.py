# AWS 인증 확인
import os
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

class WorkspaceIdEnsurer:
    def __init__(self):
        self.workspace_id = None

    def ensure_workspace_id(self):
        try:
            if "WORKSPACE_ID" in os.environ:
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
