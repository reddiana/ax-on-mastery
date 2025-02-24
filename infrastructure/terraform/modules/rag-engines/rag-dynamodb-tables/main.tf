# DynamoDB 테이블 생성
resource "aws_dynamodb_table" "workspaces" {
  name         = "Workspaces"
  billing_mode = "PAY_PER_REQUEST"
  
  hash_key  = "workspace_id"
  range_key = "object_type"

  attribute {
    name = "workspace_id"
    type = "S"
  }

  attribute {
    name = "object_type"
    type = "S"
  }

  attribute {
    name = "created_at"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled     = true
    kms_key_arn = var.kms_key_arn != "" ? var.kms_key_arn : null
  }

  lifecycle {
    // TODO: var.ratain_on_delete에 따라 삭제 방지 설정
    prevent_destroy = false
  }

  # 글로벌 보조 인덱스 (GSI) 추가
  global_secondary_index {
    name               = "by_object_type_idx"
    hash_key           = "object_type"
    range_key          = "created_at"
    projection_type    = "ALL"
  }
}

