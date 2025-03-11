
resource "aws_s3_bucket" "website_logs" {
  bucket = "website-logs-${data.aws_caller_identity.current.account_id}"
  force_destroy = !var.retain_on_delete
}

resource "aws_s3_bucket_versioning" "website_logs" {
  bucket = aws_s3_bucket.website_logs.id
  versioning_configuration {
    status = "Enabled"
  }
}

# 로그 버킷 설정
resource "aws_s3_bucket_public_access_block" "website_logs" {
  bucket = aws_s3_bucket.website_logs.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "website_logs" {
  bucket = aws_s3_bucket.website_logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# SSL 적용을 위한 버킷 정책
resource "aws_s3_bucket_policy" "website_logs_secure_transport_policy" {
  bucket = aws_s3_bucket.website_logs.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnforceSSLOnly"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.website_logs.arn,
          "${aws_s3_bucket.website_logs.arn}/*"
        ]
        Condition = {
          Bool = {
            "aws:SecureTransport": "false"
          }
        }
      }
    ]
  })
}


# 웹사이트 버킷 생성
resource "aws_s3_bucket" "website" {
  bucket = "website-${data.aws_caller_identity.current.account_id}"
  force_destroy = !var.retain_on_delete
}

resource "aws_s3_bucket_logging" "website" {
  bucket = aws_s3_bucket.website.id

  target_bucket = aws_s3_bucket.website_logs.id
  target_prefix = "logs/"
}

# 웹사이트 버킷 설정
resource "aws_s3_bucket_public_access_block" "website_bucket_public_access_block" {
  bucket = aws_s3_bucket.website.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "website_bucket_encryption" {
  bucket = aws_s3_bucket.website.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# SSL 적용을 위한 버킷 정책
resource "aws_s3_bucket_policy" "website_secure_transport_policy" {
  bucket = aws_s3_bucket.website.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnforceSSLOnly"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.website.arn,
          "${aws_s3_bucket.website.arn}/*"
        ]
        Condition = {
          Bool = {
            "aws:SecureTransport": "false"
          }
        }
      }
    ]
  })
}

/////////////////////////////////////
///// CLOUDFRONT IMPLEMENTATION /////
/////////////////////////////////////

# Origin Access Identity 생성
resource "aws_cloudfront_origin_access_identity" "s3_oai" {
  comment = "S3OAI"
}

# S3 버킷 정책 생성
resource "aws_s3_bucket_policy" "website_bucket_policy" {
  bucket = aws_s3_bucket.website.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowCloudFrontOAIRead"
        Effect    = "Allow"
        Principal = {
          AWS = aws_cloudfront_origin_access_identity.s3_oai.iam_arn
        }
        Action   = ["s3:GetObject"]
        Resource = ["${aws_s3_bucket.website.arn}/*"]
      }
    ]
  })
}

# S3 버킷 생성
resource "aws_s3_bucket" "distribution_logs" {
  bucket = "distribution-logs-${data.aws_caller_identity.current.account_id}"
  force_destroy = !var.retain_on_delete
}

resource "aws_s3_bucket_versioning" "distribution_logs" {
  bucket = aws_s3_bucket.distribution_logs.id
  versioning_configuration {
    status = "Enabled"
  }
}

# 객체 소유권 설정
resource "aws_s3_bucket_ownership_controls" "distribution_logs" {
  bucket = aws_s3_bucket.distribution_logs.id

  rule {
    object_ownership = "ObjectWriter"
  }
}

# 퍼블릭 액세스 차단
resource "aws_s3_bucket_public_access_block" "distribution_logs" {
  bucket = aws_s3_bucket.distribution_logs.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# 서버 사이드 암호화 설정
resource "aws_s3_bucket_server_side_encryption_configuration" "distribution_logs" {
  bucket = aws_s3_bucket.distribution_logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "AES256"
    }
  }
}

# SSL 강제 적용을 위한 버킷 정책
resource "aws_s3_bucket_policy" "distribution_logs" {
  bucket = aws_s3_bucket.distribution_logs.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "EnforceSSLOnly"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.distribution_logs.arn,
          "${aws_s3_bucket.distribution_logs.arn}/*"
        ]
        Condition = {
          Bool = {
            "aws:SecureTransport": "false"
          }
        }
      }
    ]
  })
}

locals {
  # 기본 URL 배열 생성
  base_file_bucket_urls = [
    "https://${var.chatbot_files_bucket_name}.s3-accelerate.amazonaws.com",
    "https://${var.chatbot_files_bucket_name}.s3.amazonaws.com"
  ]

  # uploadBucket이 존재할 경우 추가할 URL 배열
  # upload_bucket_urls = [
  #   "https://${aws_s3_bucket.upload_bucket.bucket}.s3-accelerate.amazonaws.com",
  #   "https://${aws_s3_bucket.upload_bucket.bucket}.s3.amazonaws.com"
  # ]

  # 두 배열 결합
  # file_bucket_urls = concat(local.base_file_bucket_urls, local.upload_bucket_urls)
}
