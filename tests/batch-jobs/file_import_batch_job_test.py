import argparse
import os
import sys
import uuid
import boto3
s3_client = boto3.client("s3")

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/batch-jobs/file-import-batch-job")
sys.path.append(here + "/../../src/lambda/python-sdk/python")

# IaC (CloudFormation)로 생성된 리소스의 이름을 가져오기 위한 유틸리티 함수
def get_cloudformation_output(stack_name, output_key, region="ap-northeast-2"):
    cf_client = boto3.client('cloudformation', region_name=region)
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0].get('Outputs', [])
    for output in outputs:
        if output['OutputKey'] == output_key:
            return output['OutputValue']
    return None


STACK_NAME = "AxOnMasteryStack"
def set_required_env_vars():
    # 파일 적재에 필요한 환경 변수 설정 - From CloudFormation
    # 이는 파일 적재 배치 작업 (main.py)에서 필요로 하는 환경 변수들입니다.
    #   - See: src.final/batch-jobs/file-import-batch-job/main.py
    vars_to_set = {
        "CONFIG_PARAMETER_NAME": "SharedConfigParameterName",
        "WORKSPACES_TABLE_NAME": "WorkspacesTableName",
        "DOCUMENTS_TABLE_NAME": "DocumentsTableName",
        "UPLOAD_BUCKET_NAME": "DataImportUploadBucketName",
        "PROCESSING_BUCKET_NAME": "DataImportProcessingBucketName",
        "OPEN_SEARCH_COLLECTION_ENDPOINT": "OpenSearchCollectionEndpoint"
    }
    for var, output_key in vars_to_set.items():
        if var not in os.environ or not os.environ[var]:
            value = get_cloudformation_output(
                stack_name=STACK_NAME,
                output_key=output_key,
                region=os.environ.get("AWS_REGION", "ap-northeast-2")
            )
            if value is not None:
                os.environ[var] = value
                print(f"Environment variable {var} set to: {value}")
            else:
                raise ValueError(f"Could not retrieve value for {var} from CloudFormation stack {STACK_NAME} outputs {output_key}.")

    # 상수로부터
    vars_to_set_direct = {
        "DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME": "by_compound_key_idx",
        "DOCUMENTS_BY_STATUS_INDEX": "by_status_idx"
    }
    for var, value in vars_to_set_direct.items():
        if var not in os.environ or not os.environ[var]:
            os.environ[var] = value
            print(f"Environment variable {var} set to: {value}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="File Import Batch Job Test")

    # .env 파일 경로
    parser.add_argument(
        "-e",
        "--env",
        type=str,
        default=os.path.join(os.path.dirname(__file__), "../../.env"),
        help=".env 파일의 경로 (기본값: 프로젝트 루트 경로의 .env)",
    )

    # 임포트할 파일 경로
    parser.add_argument(
        "-f",
        "--file_path",
        type=str,
        default="./YOUTH_PLM_P010002293_DA001_20241230185846000064.pdf",
        help="임포트할 파일의 경로 (필수)",
    )

    # 워크스페이스 ID: MCP 모드일 때는 환경 변수로 지정됨
    parser.add_argument(
        "-w",
        "--workspace_id",
        type=str,
        default=None,
        help="워크스페이스 ID (기본값: None)",
    )

    args = parser.parse_args()
    print(f"Importing file from {args.file_path}")
    print(f"Loading environment variables from {args.env}")
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=args.env, override=True)

    if args.workspace_id:
        os.environ["WORKSPACE_ID"] = args.workspace_id

    if not os.environ.get("WORKSPACE_ID"):
        raise ValueError("워크스페이스 ID를 제공해야 합니다. -w 혹은 --workspace_id 매개변수를 입력하거나 환경 변수 WORKSPACE_ID를 설정하세요 (export 명령 혹은 .env 파일 내).")

    set_required_env_vars()

    print("############## Environment Variables: ##############")
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")
    print("############## End of Environment Variables ##############")

    # Upload the specified file to the S3 bucket.
    aws_region = os.environ.get("AWS_REGION", "ap-northeast-2")
    file_path = args.file_path
    filename = os.path.basename(file_path)
    extension = os.path.splitext(file_path)[-1].lower()
    # Calculate the size of the file to be uploaded.
    file_size = os.path.getsize(file_path)

    # Create document through genai_core, which will add item in the document DynamoDB table.
    from genai_core.documents import create_document
    result = create_document(
        workspace_id=os.environ["WORKSPACE_ID"],
        document_type="file",
        path=filename,
        title=filename,
        size_in_bytes=file_size,
    )
    if not result:
        raise ValueError("Document creation failed. Please check the provided parameters and try again.")

    upload_bucket_name = os.environ.get("UPLOAD_BUCKET_NAME", "upload-bucket")
    document_id = os.environ["DOCUMENT_ID"] = result["document_id"]
    file_upload_object_key = f"{os.environ['WORKSPACE_ID']}/{filename}"

    # 백엔드 배치와 이중으로 실행되는 것을 방지하기 위하여 S3 이벤트 알림 임시로 비활성화
    print("Disabling S3 event notifications temporarily...")
    # 1. 현재 알림 설정을 변수에 저장 (백업)
    try:
        current_notification_config = s3_client.get_bucket_notification_configuration(
            Bucket=upload_bucket_name
        )
        print("Current notification configuration backed up")
    except Exception as e:
        current_notification_config = {}
        print(f"No existing notification configuration found: {e}")

    # 2. 알림 설정을 빈 설정으로 변경 (모든 이벤트 알림 비활성화) -> Risky 한 작업이므로 비활성화함!
    # try:
    #     s3_client.put_bucket_notification_configuration(
    #         Bucket=upload_bucket_name,
    #         NotificationConfiguration={}
    #     )
    #     print("S3 event notifications disabled")
    # except Exception as e:
    #     print(f"Failed to disable notifications: {e}")

    # 3. 파일 업로드
    try:
        print(f"Uploading file to S3 bucket: s3://{upload_bucket_name}/{file_upload_object_key}")
        s3_client.upload_file(
            Bucket=upload_bucket_name,
            Filename=file_path,
            Key=file_upload_object_key
        )
        print(f"File uploaded successfully at: s3://{upload_bucket_name}/{file_upload_object_key}")
    finally:
        # 위의 2와 연계된 작업으로 Risky한 작업이므로 비활성화함!
        # # 4. 원래 알림 설정으로 복원
        # if current_notification_config:
        #     try:
        #         s3_client.put_bucket_notification_configuration(
        #             Bucket=upload_bucket_name,
        #             NotificationConfiguration=current_notification_config
        #         )
        #         print("S3 event notifications restored")
        #     except Exception as e:
        #         print(f"Failed to restore notifications: {e}")
        # else:
        #     print("No notification configuration to restore")
        pass

    # Set the environment variable as needed by the file import batch job main.py.
    # os.environ["WORKSPACE_ID"]    # Already set from command line argument or .env file.
    os.environ["INPUT_BUCKET_NAME"] = upload_bucket_name
    os.environ["INPUT_OBJECT_KEY"] = file_upload_object_key
    # os.environ["PROCESSING_BUCKET_NAME"]  # Already set in the .env file.
    os.environ["PROCESSING_OBJECT_KEY"] = f"{os.environ['WORKSPACE_ID']}/{document_id}/content.txt"
    os.environ["AUGMENT_CHUNKS"] = "false"

    # This should be all after the environment variables are set.
    from main import main as import_batch_job_main

    # Trigger the file import batch job.
    import_batch_job_main()
