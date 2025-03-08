
resource "aws_security_group" "langchain_interface_lambda_security_group" {
  name        = "LangchainInterfaceLambdaSecurityGroup"
  description = "Security group for Langchain Interface Lambda"
  vpc_id      = var.vpc_id
}

# IAM Role for Lambda
resource "aws_iam_role" "langchain_interface_lambda_role" {
  name = "LangchainInterfaceLambdaRole"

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
resource "aws_iam_policy" "langchain_interface_lambda_role_policy" {
  name = "LangchainInterfaceLambdaRolePolicy"
  policy = jsonencode({
    "Version" : "2012-10-17",
    "Statement" : [
      {
        "Effect" : "Allow",
        "Action" : [
          "kms:*",
          "secretsmanager:*",
          "ssm:*",
          "bedrock:*",
          "logs:*",
          "comprehend:*",
          "dynamodb:*",
          "ec2:*",
          "rds-db:*",
          "s3:*",
          "sns:*",
          "sqs:*",
          "sagemaker:*",
          "aoss:*",
        ],
        "Resource" : "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "langchain_interface_lambda_role_attachment" {
  role       = aws_iam_role.langchain_interface_lambda_role.name
  policy_arn = aws_iam_policy.langchain_interface_lambda_role_policy.arn
}

# Basic execution policy for Lambda
resource "aws_iam_role_policy_attachment" "langchain_interface_lambda_role_lambda_basic_execution" {
  role       = aws_iam_role.langchain_interface_lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_cloudwatch_log_group" "langchain_interface_lambda_log_group" {
  name              = "/aws/lambda/${local.langchain_interface_lambda_function_name}"
  retention_in_days = var.log_retention
}

locals {
  langchain_interface_lambda_function_name = "LangchainInterfaceLambda"
  tmp_dir                                  = (
    fileexists("C:/Windows")
    ? replace(dirname(pathexpand("$TEMP")), "/", "\\") # Windows
    : "/tmp"                                           # Linux/MacOS
  )
  project_hash = substr(sha256(path.module), 0, 8)
  langchain_interface_lambda_tmp_dir  = "${local.tmp_dir}/terraform-lambda-${local.project_hash}/langchain-interface"
  langchain_interface_lambda_code_dir_suffix = "request-handler"
  langchain_interface_lambda_code_dir = "${path.module}/functions/${local.langchain_interface_lambda_code_dir_suffix}"
  langchain_interface_lambda_code_hash = sha1(join("", [
    for f in fileset(local.langchain_interface_lambda_code_dir, "**/*") :
    filesha1("${local.langchain_interface_lambda_code_dir}/${f}")
  ]))
  shared_code_dir = "${path.module}/../shared/python-sdk/python/genai_core"
  shared_code_hash = sha1(join("", [
    for f in fileset(local.shared_code_dir, "**/*") :
    filesha1("${local.shared_code_dir}/${f}")
  ]))
}

resource "null_resource" "prepare_langchain_interface_lambda_code" {
  triggers = {
    lambda_code = local.langchain_interface_lambda_code_hash
    shared_code = local.shared_code_hash
    tmp_dir_check = timestamp()   # Just kickstart.
  }

  provisioner "local-exec" {
    command = <<EOF
      ${fileexists("C:/Windows") ? "if not exist ${local.langchain_interface_lambda_tmp_dir} mkdir ${local.langchain_interface_lambda_tmp_dir}" : "mkdir -p ${local.langchain_interface_lambda_tmp_dir}"}
      ${fileexists("C:/Windows") ? "xcopy /E /I /Y" : "cp -r"} ${local.langchain_interface_lambda_code_dir} ${local.langchain_interface_lambda_tmp_dir}/
      ${fileexists("C:/Windows") ? "xcopy /E /I /Y" : "cp -r"} ${local.shared_code_dir} ${local.langchain_interface_lambda_tmp_dir}/${local.langchain_interface_lambda_code_dir_suffix}/
    EOF
  }
}

data "archive_file" "langchain_interface_lambda_code" {
  type        = "zip"
  source_dir  = "${local.langchain_interface_lambda_tmp_dir}/${local.langchain_interface_lambda_code_dir_suffix}"
  output_path = "langchain_interface_lambda.zip"
  depends_on = [null_resource.prepare_langchain_interface_lambda_code]
}

resource "aws_lambda_function" "langchain_interface" {
  function_name = local.langchain_interface_lambda_function_name
  description   = "Langchain Interface Lambda"
  filename      = data.archive_file.langchain_interface_lambda_code.output_path
  role          = aws_iam_role.langchain_interface_lambda_role.arn
  handler       = "index.handler"
  layers = [var.lambda_powertools_layer_arn, var.common_lambda_layer_arn]
  runtime       = var.python_runtime
  architectures = [var.lambda_architecture]
  memory_size   = 1024
  timeout       = 900
  vpc_config {
    subnet_ids = var.private_subnets
    security_group_ids = [aws_security_group.langchain_interface_lambda_security_group.id]
  }
  logging_config {
    log_format = "JSON"
    log_group  = aws_cloudwatch_log_group.langchain_interface_lambda_log_group.name
  }
  environment {
    variables = merge(
      var.default_environment_variables,
      {
        CHATBOT_FILES_BUCKET_NAME: props.chatbotFilesBucket.bucketName,
        CONFIG_PARAMGER_NAME: var.config_parameter_name,
        SESSIONS_TABLE_NAME: aws_dynamodb_table.sessions_table.name,
        SESSIONS_BY_USER_ID_INDEX_NAME: props.byUserIdIndex,
        APPLICATIONS_TABLE_NAME: props.applicationTable.tableName,
        API_KEYS_SECRETS_ARN: props.shared.apiKeysSecret.secretArn,
        MESSAGES_TOPIC_ARN: props.messagesTopic.topicArn,
        WORKSPACES_TABLE_NAME:
              props.ragEngines?.workspacesTable.tableName ?? "",
        WORKSPACES_BY_OBJECT_TYPE_INDEX_NAME:
              props.ragEngines?.workspacesByObjectTypeIndexName ?? "",
        AURORA_DB_USER: AURORA_DB_USERS.READ_ONLY,
        AURORA_DB_HOST:
                    props.ragEngines?.auroraPgVector?.database?.clusterEndpoint
              ?.hostname ?? "",
        AURORA_DB_PORT:
                props.ragEngines?.auroraPgVector?.database?.clusterEndpoint?.port +
        "",
        SAGEMAKER_RAG_MODELS_ENDPOINT:
                    props.ragEngines?.sageMakerRagModels?.model?.endpoint
              ?.attrEndpointName ?? "",
        OPEN_SEARCH_COLLECTION_ENDPOINT:
                props.ragEngines?.openSearchVector?.openSearchCollectionEndpoint ??
          "",
        DEFAULT_KENDRA_INDEX_ID:
                  props.ragEngines?.kendraRetrieval?.kendraIndex?.attrId ?? "",
        DEFAULT_KENDRA_INDEX_NAME:
                  props.ragEngines?.kendraRetrieval?.kendraIndex?.name ?? "",
        DEFAULT_KENDRA_S3_DATA_SOURCE_ID:
                  props.ragEngines?.kendraRetrieval?.kendraS3DataSource?.attrId ?? "",
        DEFAULT_KENDRA_S3_DATA_SOURCE_BUCKET_NAME:
                  props.ragEngines?.kendraRetrieval?.kendraS3DataSourceBucket
              ?.bucketName ?? "",      }
    )
  }
  publish = true
  depends_on = [aws_cloudwatch_log_group.graphql_api_handler_lambda_log_group]
}
