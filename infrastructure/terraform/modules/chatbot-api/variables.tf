# DynamoDB 테이블
variable "retain_on_delete" {
  description = "Whether to retain the table when destroying"
  type        = bool
  default     = false
}

variable "kms_key_arn" {
  description = "ARN of the KMS key for encryption"
  type        = string
  default     = null
}

# GraphQL AppSync
variable "api_name" {
  default = "ChatbotGraphqlApi"
}

variable "cognito_user_pool_id" {
  description = "Cognito User Pool ID"
}

variable "log_retention" {
  description = "CloudWatch log retention period in days"
  type        = number
  default     = 7
}

variable "enable_xray" {
  description = "Enable AWS X-Ray tracing"
  type        = bool
  default     = false
}

variable "is_private" {
  description = "Define if API visibility is private"
  type        = bool
  default     = false
}
