# DynamoDB 테이블
output "session_table_arn" {
  value = aws_dynamodb_table.sessions_table.arn
}

output "sessions_table_name" {
  value = aws_dynamodb_table.sessions_table.name
}

output "sessions_table_gsi_name" {
  value = local.sessions_table_gsi_name
}
