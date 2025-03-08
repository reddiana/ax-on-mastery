variable "vpc_id" {
}

variable "log_retention" {
  description = "CloudWatch log retention period in days"
  type        = number
  default     = 7
}

variable "private_subnets" {
}
variable "lambda_powertools_layer_arn" {
}
variable "common_lambda_layer_arn" {
}
variable "default_environment_variables" {
}
variable "config_parameter_name" {
}

# Lambda function
variable "python_runtime" {
  description = "Python runtime version"
  type        = string
  default     = "python3.11"
}

variable "lambda_architecture" {
  description = "Lambda architecture"
  type        = string
  default     = "x86_64"
}
