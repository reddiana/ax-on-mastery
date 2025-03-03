# AppSync GraphQL API 생성
resource "aws_appsync_graphql_api" "chatbot_api" {
  name                = var.api_name
  authentication_type = "AMAZON_COGNITO_USER_POOLS"
  schema             = file("${path.module}/schema/schema.graphql")
  xray_enabled       = var.enable_xray

  log_config {
    cloudwatch_logs_role_arn = aws_iam_role.appsync_logging_role.arn
    field_log_level          = "INFO"
  }

  additional_authentication_provider {
    authentication_type = "AWS_IAM"
  }

  user_pool_config {
    user_pool_id = var.cognito_user_pool_id
    default_action  = "ALLOW"
  }

  visibility = var.is_private ? "PRIVATE" : "GLOBAL"
}

# AppSync 로그 설정용 IAM Role
resource "aws_iam_role" "appsync_logging_role" {
  name = "AppSyncLoggingRole"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "appsync.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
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
    Statement = [{
      Effect   = "Allow"
      Action   = ["logs:*"]
      Resource = "*"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "attach_logging_policy" {
  role       = aws_iam_role.appsync_logging_role.name
  policy_arn = aws_iam_policy.appsync_logging_policy.arn
}
