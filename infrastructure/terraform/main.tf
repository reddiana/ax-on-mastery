module "shared" {
  source = "./modules/shared"
  environment = var.environment
}

module "authentication" {
  source = "./modules/authentication"
}

module "models" {
  source = "./modules/models"
}

module "rag_engines" {
  source = "./modules/rag-engines"
  config = module.shared.config
  vpc_id = module.shared.vpc_id
  vpc_cidr_block = module.shared.vpc_cidr_block
  private_subnets = module.shared.private_subnets
  isolated_subnets = module.shared.isolated_subnets
  lambda_powertools_layer_arn = module.shared.lambda_powertools_layer_arn
  common_lambda_layer_arn = module.shared.common_lambda_layer_arn
  default_environment_variables = module.shared.default_environment_variables
}

module "chatbot-api" {
  source = "./modules/chatbot-api"
  cognito_user_pool_id = module.authentication.cognito_user_pool_id
  vpc_id = module.shared.vpc_id
  private_subnets = module.shared.private_subnets
  lambda_powertools_layer_arn = module.shared.lambda_powertools_layer_arn
  common_lambda_layer_arn = module.shared.common_lambda_layer_arn
  default_environment_variables = module.shared.default_environment_variables
  config_parameter_name = module.shared.config_parameter_name
  x_origin_verify_secret_arn = module.shared.x_origin_verify_secret_arn
  api_keys_secrets_arn = module.shared.api_keys_secrets_arn
  vpc_nat_public_ips = module.shared.nat_public_ips
}

# module "sns" {
#   source = "./modules/sns"
# }
#
# module "sqs" {
#   source = "./modules/sqs"
# }
#
# module "lambda" {
#   source = "./modules/lambda"
#   sns_topic_arn = module.sns.sns_topic_arn
# }
#
# module "cognito" {
#   source = "./modules/cognito"
# }
#
# module "cloudwatch" {
#   source = "./modules/cloudwatch"
#   lambda_function_name = module.lambda.lambda_function_name
# }
#
# module "s3" {
#   source = "./modules/s3"
# }
#
# module "apigateway" {
#   source = "./modules/apigateway"
# }

# output "sns_topic_arn" {
#   value = module.sns.sns_topic_arn
# }
#
# output "lambda_function_name" {
#   value = module.lambda.lambda_function_name
# }
#
# output "cognito_user_pool_id" {
#   value = module.cognito.cognito_user_pool_id
# }
#
# output "s3_bucket_name" {
#   value = module.s3.s3_bucket_name
# }

