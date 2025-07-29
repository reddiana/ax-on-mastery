import argparse
import os
import sys
import uuid
import boto3
s3_client = boto3.client("s3")

here = os.path.dirname(__file__)
sys.path.append(here + "/../../src/batch-jobs/file-import-batch-job")
from main import main as import_batch_job_main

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
        default="./WON_PLM_P010002385_DA001_20250121135656000610.pdf",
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

    print("############## Environment Variables: ##############")
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")
    print("############## End of Environment Variables ##############")

    # Upload the specified file to the S3 bucket.
    aws_region = os.environ.get("AWS_REGION", "ap-northeast-2")
    upload_bucket_name = os.environ.get("UPLOAD_BUCKET_NAME", "upload-bucket")
    document_id = os.environ["DOCUMENT_ID"] = str(uuid.uuid4())
    filename = os.path.basename(args.file_path)
    extension = os.path.splitext(args.file_path)[-1].lower()
    file_upload_object_key = f"{os.environ['WORKSPACE_ID']}/{filename}"
    print(f"Uploading file to S3 bucket: s3://{upload_bucket_name}/{file_upload_object_key}")
    s3_client.upload_file(
        Bucket=upload_bucket_name,
        Filename=args.file_path,
        Key=file_upload_object_key
    )
    print(f"File uploaded successfully at: s3://{upload_bucket_name}/{file_upload_object_key}")

    # Set the environment variable as needed by the file import batch job main.py.
    # os.environ["WORKSPACE_ID"]    # Already set from command line argument or .env file.
    # os.environ["DOCUMENT_ID"]     # Already set from UUID generation above.
    os.environ["INPUT_BUCKET_NAME"] = upload_bucket_name
    os.environ["INPUT_OBJECT_KEY"] = file_upload_object_key
    # os.environ["PROCESSING_BUCKET_NAME"]  # Already set in the .env file.
    os.environ["PROCESSING_OBJECT_KEY"] = f"{os.environ['WORKSPACE_ID']}/{document_id}/content.txt"
    os.environ["AUGMENT_CHUNKS"] = "false"

    # Trigger the file import batch job.
    import_batch_job_main()
