# resource "aws_kms_key" "shared_kms_key" {
#   description         = "KMS key for shared resources"
#   enable_key_rotation = true
# }
#
# resource "aws_kms_key" "queue_kms_key" {
#   description         = "KMS key for shared queue resources"
#   enable_key_rotation = true
# }

resource "aws_vpc" "main" {
  cidr_block = "10.0.0.0/16"
  enable_dns_support = true
  enable_dns_hostnames = true
}

resource "aws_secretsmanager_secret" "x_origin_verify" {
  name = "x-origin-verify-secret-${var.environment}"
}

resource "aws_secretsmanager_secret" "api_keys" {
  name = "api-keys-secret-${var.environment}"
}

resource "aws_ssm_parameter" "config" {
  name  = "/shared/config-${var.environment}"
  type  = "String"
  value = jsonencode({ environment = var.environment })
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
}

resource "aws_vpc_endpoint" "secrets_manager" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.secretsmanager"
  vpc_endpoint_type = "Interface"
}

# Endpoint for KMS.
resource "aws_vpc_endpoint" "kms" {
  vpc_id       = aws_vpc.main.id
  service_name = "com.amazonaws.${var.region}.kms"
  vpc_endpoint_type = "Interface"
}
