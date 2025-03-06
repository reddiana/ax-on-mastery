# AppSync GraphQL API 생성
resource "aws_appsync_graphql_api" "chatbot_api" {
  name                = var.api_name
  authentication_type = "AMAZON_COGNITO_USER_POOLS"
  schema = file("${path.module}/schema/schema.graphql")
  xray_enabled        = var.enable_xray

  log_config {
    cloudwatch_logs_role_arn = aws_iam_role.appsync_logging_role.arn
    field_log_level          = "INFO"
  }

  additional_authentication_provider {
    authentication_type = "AWS_IAM"
  }

  user_pool_config {
    user_pool_id   = var.cognito_user_pool_id
    default_action = "ALLOW"
  }

  visibility = var.is_private ? "PRIVATE" : "GLOBAL"
}

# AppSync 로그 설정용 IAM Role
resource "aws_iam_role" "appsync_logging_role" {
  name = "AppSyncLoggingRole"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "appsync.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })
}

# # CloudWatch Log Group 생성 (AppSync 로그용)
resource "aws_cloudwatch_log_group" "appsync_log_group" {
  name              = "/aws/appsync/${var.api_name}"
  retention_in_days = var.log_retention
}

resource "aws_iam_policy" "appsync_logging_policy" {
  name        = "AppSyncLoggingPolicy"
  description = "Policy for AppSync to log into CloudWatch"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action = ["logs:*"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "attach_logging_policy" {
  role       = aws_iam_role.appsync_logging_role.name
  policy_arn = aws_iam_policy.appsync_logging_policy.arn
}

# GraphQL 리졸버 설정
locals {
  graphql_api_handler_lambda_function_name = "GraphQLApiHandler"
  tmp_dir                                  = (
    fileexists("C:/Windows")
    ? replace(dirname(pathexpand("$TEMP")), "/", "\\") # Windows
    : "/tmp"                                           # Linux/MacOS
  )
  project_hash = substr(sha256(path.module), 0, 8)
  graphql_api_handler_lambda_tmp_dir  = "${local.tmp_dir}/terraform-lambda-${local.project_hash}/graphql-api-handler"
  graphql_api_handler_lambda_code_dir_suffix = "api-handler"
  graphql_api_handler_lambda_code_dir = "${path.module}/functions/${local.graphql_api_handler_lambda_code_dir_suffix}"
  graphql_api_handler_lambda_code_hash = sha1(join("", [
    for f in fileset(local.graphql_api_handler_lambda_code_dir, "**/*") :
    filesha1("${local.graphql_api_handler_lambda_code_dir}/${f}")
  ]))
  shared_code_dir = "${path.module}/../shared/layers/python-sdk/python/genai_core"
  shared_code_hash = sha1(join("", [
    for f in fileset(local.shared_code_dir, "**/*") :
    filesha1("${local.shared_code_dir}/${f}")
  ]))
}

resource "aws_security_group" "api_security_group" {
  name        = "ApiSecurityGroup"
  description = "Security Group for API"
  vpc_id      = var.vpc_id
}

# IAM Role for Lambda
resource "aws_iam_role" "graphql_api_handler_lambda_role" {
  name = "lambda_execution_role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })
}

# TODO: 실제 운영 환경에서는 최소한의 권한만 부여할 것
resource "aws_iam_policy" "graphql_api_handler_lambda_role_policy" {
  name = "${local.graphql_api_handler_lambda_function_name}LambdaRolePolicy"
  policy = jsonencode({
    "Version" : "2012-10-17",
    "Statement" : [
      {
        "Effect" : "Allow",
        "Action" : [
          "kms:*",
          "dynamodb:*",
          "lambda:*",
          "rds-db:*",
          "states:*",
          "aoss:*",
          "sagemaker:*",
          "bedrock:*",
          "comprehend:*",
          "cognito-idp:*",
          "secretsmanager:*",
          "ssm:*",
          "s3:*",
          "logs:*",
          "ec2:*"
        ],
        "Resource" : "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "graphql_api_handler_lambda_role_attachment" {
  role       = aws_iam_role.graphql_api_handler_lambda_role.name
  policy_arn = aws_iam_policy.graphql_api_handler_lambda_role_policy.arn
}

# VPC access policy for Lambda
resource "aws_iam_role_policy_attachment" "graphql_api_handler_lambda_role_lambda_basic_execution" {
  role       = aws_iam_role.graphql_api_handler_lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "graphql_api_handler_lambda_log_group" {
  name              = "/aws/lambda/${local.graphql_api_handler_lambda_function_name}"
  retention_in_days = var.log_retention
}

# 소스 코드 준비를 위한 로컬 실행
resource "null_resource" "prepare_graphql_api_handler_lambda_code" {
  triggers = {
    # Lambda 함수 코드 변경 감지
    lambda_code = local.graphql_api_handler_lambda_code_hash
    # 공유 코드 디렉토리의 모든 파일 변경 감지
    shared_code = local.shared_code_hash
    # tmp 디렉토리가 없을 때도 트리거되도록 현재 시간 추가
    tmp_dir_check = timestamp()
  }

  provisioner "local-exec" {
    command = <<EOF
      ${fileexists("C:/Windows") ? "if not exist ${local.graphql_api_handler_lambda_tmp_dir} mkdir ${local.graphql_api_handler_lambda_tmp_dir}" : "mkdir -p ${local.graphql_api_handler_lambda_tmp_dir}"}
      ${fileexists("C:/Windows") ? "xcopy /E /I /Y" : "cp -r"} ${local.graphql_api_handler_lambda_code_dir} ${local.graphql_api_handler_lambda_tmp_dir}/
      ${fileexists("C:/Windows") ? "xcopy /E /I /Y" : "cp -r"} ${local.shared_code_dir} ${local.graphql_api_handler_lambda_tmp_dir}/${local.graphql_api_handler_lambda_code_dir_suffix}/
    EOF
  }
}

# 공유 코드와 Lambda 함수 코드를 함께 ZIP으로 패키징
data "archive_file" "graphql_api_handler_lambda_zip" {
  type        = "zip"
  source_dir  = "${local.graphql_api_handler_lambda_tmp_dir}/${local.graphql_api_handler_lambda_code_dir_suffix}"
  # output_path = "${local.graphql_api_handler_lambda_tmp_dir}/lambda.zip"
  output_path = "graphql_api_handler_lambda.zip"
  depends_on = [null_resource.prepare_graphql_api_handler_lambda_code]
}

# 임시 디렉토리 정리
resource "null_resource" "cleanup_temporary_graphql_api_handler_lambda_code" {
  triggers = {
    lambda_zip = data.archive_file.graphql_api_handler_lambda_zip.output_path
  }

  provisioner "local-exec" {
    command = fileexists("C:/Windows") ? "if exist ${local.graphql_api_handler_lambda_tmp_dir} rmdir /S /Q ${local.graphql_api_handler_lambda_tmp_dir}" : "rm -rf ${local.graphql_api_handler_lambda_tmp_dir}"
  }

  depends_on = [aws_lambda_function.graphql_api_handler]
}

resource "aws_lambda_function" "graphql_api_handler" {
  function_name = local.graphql_api_handler_lambda_function_name
  description   = "Main GraphQL resolver"
  filename      = data.archive_file.graphql_api_handler_lambda_zip.output_path
  role          = aws_iam_role.graphql_api_handler_lambda_role.arn
  handler       = "index.handler"
  layers = [var.lambda_powertools_layer_arn, var.common_lambda_layer_arn]
  runtime       = var.python_runtime
  architectures = [var.lambda_architecture]
  memory_size   = 1024
  timeout       = 600
  vpc_config {
    subnet_ids = var.private_subnets
    security_group_ids = [aws_security_group.api_security_group.id]
  }
  logging_config {
    log_format = "JSON"
    log_group  = aws_cloudwatch_log_group.graphql_api_handler_lambda_log_group.name
  }
  environment {
    variables = merge(
      var.default_environment_variables,
      {
        CONFIG_PARAMGER_NAME: var.config_parameter_name,
        # TODO: 세이지메이커 모델 - 현재는 비어 있음
        MODELS_PARAMETER_NAME: "[]",
        X_ORIGIN_VERIFY_SECRET_ARN: var.x_origin_verify_secret_arn,
        API_KEYS_SECRETS_ARN: var.api_keys_secrets_arn,
        SESSIONS_TABLE_NAME: aws_dynamodb_table.sessions_table.name,
        SESSIONS_BY_USER_ID_INDEX_NAME: local.sessions_table_gsi_name
      }
    )
  }
  publish = true
  depends_on = [aws_cloudwatch_log_group.graphql_api_handler_lambda_log_group]
}

# Lambda Alias 생성
resource "aws_lambda_alias" "graphql_api_handler_lambda_alias" {
  name             = "Prod"
  function_name    = aws_lambda_function.graphql_api_handler.function_name
  function_version = aws_lambda_function.graphql_api_handler.version
}

# Provisioned Concurrency 설정
# 이슈: Numpy는 런타임 아키텍처와 맞는 머신에서 빌드디어야 함 -> 도커를 써야하나?!
# See: https://github.com/numpy/numpy/issues/27338
# And also: https://repost.aws/knowledge-center/lambda-import-module-error-python
resource "aws_lambda_provisioned_concurrency_config" "graphql_api_handler_lambda_concurrency" {
  # TODO: 현재 환경 변수가 완전히 설정되지 않았으므로 초기화 과정에서 실패함
  # 일단 생성하지 않음
  count = 0
  function_name                     = aws_lambda_function.graphql_api_handler.function_name
  qualifier                          = aws_lambda_alias.graphql_api_handler_lambda_alias.name
  provisioned_concurrent_executions  = 5
  depends_on = [aws_lambda_alias.graphql_api_handler_lambda_alias]
}

# AppSync Lambda 데이터 소스
resource "aws_appsync_datasource" "proxy_resolver_function" {
  api_id           = aws_appsync_graphql_api.chatbot_api.id
  name             = "proxyResolverFunction"
  service_role_arn = aws_iam_role.appsync_lambda_role.arn
  type             = "AWS_LAMBDA"

  lambda_config {
    # Lambda 함수 대신 alias를 사용하여 콜드 스타트 방지
    function_arn = aws_lambda_alias.graphql_api_handler_lambda_alias.arn
  }
}

# AppSync가 Lambda를 호출할 수 있도록 하는 IAM Role
resource "aws_iam_role" "appsync_lambda_role" {
  name = "appsync-lambda-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "appsync.amazonaws.com"
        }
      }
    ]
  })
}

# Lambda 호출 권한을 부여하는 IAM Policy
resource "aws_iam_role_policy" "lambda_invoke_policy" {
  name = "lambda-invoke-policy"
  role = aws_iam_role.appsync_lambda_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "lambda:InvokeFunction"
        ]
        Resource = [
          aws_lambda_alias.graphql_api_handler_lambda_alias.arn
        ]
      }
    ]
  })
}
