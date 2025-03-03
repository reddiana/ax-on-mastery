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
