locals {
  powertools_layer_js_arn = "arn:aws:lambda:${data.aws_region.current.name}:094274105915:layer:AWSLambdaPowertoolsTypeScript:22"
}

# SNS Topic 생성
resource "aws_sns_topic" "messages_topic" {
  name              = "messages-topic"
}

# SQS Queue (Dead Letter Queue) 생성
resource "aws_sqs_queue" "outgoing_message_dlq" {
  name = "outgoing-messages-dlq"
  sqs_managed_sse_enabled = true
}

# 메인 SQS Queue 생성
resource "aws_sqs_queue" "outgoing_messages_queue" {
  name = "outgoing-messages-queue"
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.outgoing_message_dlq.arn
    maxReceiveCount     = 3
  })

  sqs_managed_sse_enabled = true
}

# SQS Queue Policy
resource "aws_sqs_queue_policy" "outgoing_messages_queue_policy" {
  queue_url = aws_sqs_queue.outgoing_messages_queue.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = ["events.amazonaws.com", "sqs.amazonaws.com"]
        }
        Action   = "sqs:SendMessage"
        Resource = aws_sqs_queue.outgoing_messages_queue.arn
      }
    ]
  })
}


# Lambda 함수
resource "aws_security_group" "realtime_resolver_lambda_security_group" {
  name        = "RealtimeResolverLamberSecurityGroup"
  description = "Security Group for Realtime Resolver Lambda Function"
  vpc_id      = var.vpc_id
}

resource "aws_iam_role" "realtime_resolver_lambda_role" {
  name = "realtime-resolver-lambda-execution-role"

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
resource "aws_iam_policy" "realtime_resolver_lambda_role_policy" {
  name = "RealtimeResolverLambdaRolePolicy"
  policy = jsonencode({
    "Version" : "2012-10-17",
    "Statement" : [
      {
        "Effect" : "Allow",
        "Action" : [
          "kms:*",
          "logs:*",
          "dynamodb:*",
          "ec2:*",
          "sns:*",
        ],
        "Resource" : "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "realtime_resolve_lambda_role_attachment" {
  role       = aws_iam_role.realtime_resolver_lambda_role.name
  policy_arn = aws_iam_policy.realtime_resolver_lambda_role_policy.arn
}

# Basic execution policy for Lambda
resource "aws_iam_role_policy_attachment" "realtime_resolve_lambda_role_lambda_basic_execution" {
  role       = aws_iam_role.realtime_resolver_lambda_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "realtime_resolver_lambda_log_group" {
  name              = "/aws/lambda/realtime-resolver"
  retention_in_days = var.log_retention
}

data "archive_file" "lambda_realtime_resolver_zip" {
  type        = "zip"
  source_dir  = "${path.module}/functions/resolvers/send-query-lambda-resolver"
  output_path = "${path.module}/lambda_realtime_resolver_function.zip"
}

# Lambda Function (Resolver)
resource "aws_lambda_function" "realtime_resolver" {
  function_name    = "lambda-resolver"
  description      = "Appsync resolver handling LLM Queries"
  filename         = data.archive_file.lambda_realtime_resolver_zip.output_path
  role            = aws_iam_role.realtime_resolver_lambda_role.arn
  handler         = "index.handler"
  layers = [var.lambda_powertools_layer_arn]
  runtime         = "python3.11"
  memory_size = 1024
  vpc_config {
    subnet_ids         = var.private_subnets
    security_group_ids = [aws_security_group.realtime_resolver_lambda_security_group.id]
  }
  logging_config {
    log_format = "JSON"
    log_group = aws_cloudwatch_log_group.realtime_resolver_lambda_log_group.name
  }
  environment {
    variables = merge(
      var.default_environment_variables,
      {
        SNS_TOPIC_ARN = aws_sns_topic.messages_topic.arn
        APPLICATIONS_TABLE_NAME = aws_dynamodb_table.application.name
      }
    )
  }
  publish = true
}

# Lambda 함수 별칭 생성
resource "aws_lambda_alias" "realtime_resolver_lambda_alias" {
  name             = "Prod"
  function_name    = aws_lambda_function.realtime_resolver.function_name
  function_version = aws_lambda_function.realtime_resolver.version
}

# 프로비저닝된 동시성에 대한 IAM 권한 (필요한 경우)
# resource "aws_iam_role_policy_attachment" "lambda_concurrent_execution" {
#   role       = aws_lambda_function.resolver.role
#   policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaRole"
# }


# # Lambda Function (Outgoing Message Handler)
# resource "aws_lambda_function" "outgoing_handler" {
#   filename         = "outgoing_handler.zip"
#   function_name    = "outgoing-message-handler"
#   role            = aws_iam_role.lambda_role.arn
#   handler         = "index.handler"
#   runtime         = "nodejs18.x"
#
#   environment {
#     variables = {
#       GRAPHQL_ENDPOINT      = var.appsync_graphql_url
#       COGNITO_USER_POOL_ID = var.cognito_user_pool_id
#     }
#   }
#
#   vpc_config {
#     subnet_ids         = var.subnet_ids
#     security_group_ids = var.security_group_ids
#   }
#
#   layers = [var.powertools_layer_js_arn]
# }
#
# # AppSync Resolvers
# resource "aws_appsync_resolver" "send_message" {
#   api_id      = var.appsync_api_id
#   type        = "Mutation"
#   field       = "sendQuery"
#   data_source = aws_appsync_datasource.lambda.name
# }
#
# resource "aws_appsync_resolver" "publish_response" {
#   api_id      = var.appsync_api_id
#   type        = "Mutation"
#   field       = "publishResponse"
#   data_source = aws_appsync_datasource.none.name
#
#   request_template  = file("publish-response-resolver-request.vtl")
#   response_template = file("publish-response-resolver-response.vtl")
# }
#
# resource "aws_appsync_resolver" "subscription" {
#   api_id      = var.appsync_api_id
#   type        = "Subscription"
#   field       = "receiveMessages"
#   data_source = aws_appsync_datasource.none.name
#
#   request_template  = file("subscribe-resolver-request.vtl")
#   response_template = file("subscribe-resolver-response.vtl")
# }
#
# # AppSync Datasources
# resource "aws_appsync_datasource" "lambda" {
#   api_id           = var.appsync_api_id
#   name             = "realtimeResolverFunction"
#   service_role_arn = aws_iam_role.appsync_role.arn
#   type             = "AWS_LAMBDA"
#
#   lambda_config {
#     function_arn = aws_lambda_function.resolver.arn
#   }
# }
#
# resource "aws_appsync_datasource" "none" {
#   api_id = var.appsync_api_id
#   name   = "relay-source"
#   type   = "NONE"
# }
