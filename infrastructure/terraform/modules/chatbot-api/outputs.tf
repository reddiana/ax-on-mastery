# DynamoDB 테이블
output "table_arn" {
  value = aws_dynamodb_table.sessions_table.arn
}

output "table_name" {
  value = aws_dynamodb_table.sessions_table.name
}
