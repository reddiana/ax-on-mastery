# AWS Provider 설정
terraform {
  # environments = ["dev", "prod"] -> Current directory.
  source = "../..//"

  extra_arguments "common_vars" {
    commands = ["apply", "plan", "destroy"]
    arguments = [
      "-var-file=${find_in_parent_folders("common.tfvars")}"
    ]
  }
}

# 원격 상태 관리 (S3 + DynamoDB)
remote_state {
  backend = "s3"
  config = {
    bucket  = "ax-on-general-terraform-state-${get_aws_account_id()}"
    key = "${get_env("DEPLOYEE_AWS_ACCOUNT_ID", get_aws_account_id())}/${get_env("AXOG_ENVIRONMENT", "dev")}/terraform.tfstate"    # 환경 및 계정별 State 파일 분리
    region  = get_env("AWS_REGION", "ap-northeast-2")
    encrypt = true
    bucket_sse_algorithm = "AES256"
    dynamodb_table = get_env("AXOG_TF_LOCK_TABLE", "ax-on-general-terraform-lock")
  }
}

# Reference: Manage multiaccount and multi-Region infrastructure in Terraform using AWS Cloud9
# - See: https://aws.amazon.com/ko/blogs/infrastructure-and-automation/manage-multiaccount-multi-region-infrastructure-terraform-aws-cloud9/
inputs = {
  deployer_aws_account_id = get_aws_account_id()
  deployee_aws_account_id = get_env("DEPLOYEE_AWS_ACCOUNT_ID", get_aws_account_id())  # Default: Deployer 계정
  region = get_env("AWS_REGION", "ap-northeast-2")
  bedrock_region = get_env("AWS_BEROCK_REGION", "us-west-2")
  environment = get_env("AXOG_ENVIRONMENT", "dev")
  prefix = get_env("AXOG_PREFIX", "")
}
