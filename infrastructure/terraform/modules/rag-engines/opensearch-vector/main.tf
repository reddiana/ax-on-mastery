# See:
# - https://aws.amazon.com/blogs/big-data/deploy-amazon-opensearch-serverless-with-terraform/
# - https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/opensearchserverless_collection#type
resource "aws_security_group" "opensearch_vector" {
  name        = "${var.opensearch_collection_name}-sg"
  description = "Allow inbound traffic to OpenSearch Serverless collection"
  vpc_id      = var.vpc_id

  ingress {
    description = "TLS from VPC and optionally from the internet"
    from_port   = 0
    to_port = 443
    # TLS
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr_block]
  }

  egress {
    description = "Allow all outbound traffic by default"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

locals {
  collection_allow_from_public = var.opensearch_dashboard_allow_from_public ? true : false
  dashboard_allow_from_public  = var.opensearch_dashboard_allow_from_public ? true : false
}

# (참고) OpenSearch가 Public 접근을 허용할 경우 사용되지 않음
# Creates a VPC endpoint
resource "aws_opensearchserverless_vpc_endpoint" "opensearch_vector" {
  name       = "${var.opensearch_collection_name}-vpce"
  vpc_id     = var.vpc_id
  subnet_ids = var.isolated_subnets
  security_group_ids = [aws_security_group.opensearch_vector.id]
}

# 네트워크 보안 정책
resource "aws_opensearchserverless_security_policy" "opensearch_vector_network_policy" {
  name        = "${var.opensearch_collection_name}-network"
  type        = "network"
  description = "Public access for dashboard, public access for collection endpoint"
  policy = jsonencode([
    {
      Description = "VPC access for collection endpoint",
      Rules = [
        {
          ResourceType = "collection",
          Resource = [
            "collection/${var.opensearch_collection_name}"
          ]
        }
      ],
      AllowFromPublic = true
      # Public 접근을 막을 경우에는 아래를 적용할 것
      # AllowFromPublic = local.collection_allow_from_public,
      # SourceVPCEs = local.collection_allow_from_public ? [] : [
      #   aws_opensearchserverless_vpc_endpoint.opensearch_vector.id
      # ]
    },
    {
      Description = "Public access for dashboards",
      Rules = [
        {
          ResourceType = "dashboard"
          Resource = [
            "collection/${var.opensearch_collection_name}"
          ]
        }
      ],
      AllowFromPublic = true
      # Public 접근을 막을 경우에는 아래를 적용할 것
      # AllowFromPublic = true,
      # SourceVPCEs = local.dashboard_allow_from_public ? [] : [
      #   aws_opensearchserverless_vpc_endpoint.opensearch_vector.id
      # ]
    }
  ])
}

# 암호화 정책
resource "aws_opensearchserverless_security_policy" "opensearch_vector_encryption_policy" {
  name        = "${var.opensearch_collection_name}-enc"
  type        = "encryption"
  description = "OpenSearch Serverless encryption policy"
  policy = jsonencode({
    Rules = [
      {
        ResourceType = "collection",
        Resource = [
          "collection/${var.opensearch_collection_name}"
        ]
      }
    ],
    AWSOwnedKey = true
  })
}

# 데이터 접근 정책
# (주의) 현재 CDK 소스의 빠른 전환을 위해 주체 및 권한이 폭넓게 정의되어 있음
# TODO: 실제 운영 환경에서는 최소한의 권한만 부여할 것
resource "aws_opensearchserverless_access_policy" "opensearch_vector_data_access_policy" {
  name        = "${var.opensearch_collection_name}-data"
  type        = "data"
  description = "Allow index and collection access"
  policy = jsonencode([
    {
      Rules = [
        {
          ResourceType = "index",
          Resource = [
            "index/${var.opensearch_collection_name}/*"
          ],
          Permission = [
            "aoss:*"
          ]
        },
        {
          ResourceType = "collection",
          Resource = [
            "collection/${var.opensearch_collection_name}"
          ],
          Permission = [
            "aoss:*"
          ]
        }
      ],
      Principal = [
        "arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"
      ]
    }
  ])
}

# OpenSearch 서버리스 컬렉션
resource "aws_opensearchserverless_collection" "opensearch_vector" {
  name        = var.opensearch_collection_name
  description = "OpenSearch Serverless collection"
  type        = "VECTORSEARCH"
  depends_on = [
    aws_opensearchserverless_security_policy.opensearch_vector_network_policy,
    aws_opensearchserverless_security_policy.opensearch_vector_encryption_policy,
    aws_opensearchserverless_access_policy.opensearch_vector_data_access_policy
  ]
}
