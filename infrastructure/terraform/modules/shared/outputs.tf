output "shared_vpc_id" {
  value = aws_vpc.main.id
}

# output "kms_key_arn" {
#   value = aws_kms_key.shared_kms_key.arn
# }
#
# output "queue_kms_key_arn" {
#   value = aws_kms_key.queue_kms_key.arn
# }

output "x_origin_verify_secret_arn" {
  value = aws_secretsmanager_secret.x_origin_verify.arn
}

output "api_keys_secret_arn" {
  value = aws_secretsmanager_secret.api_keys.arn
}

output "config_parameter_arn" {
  value = aws_ssm_parameter.config.arn
}
