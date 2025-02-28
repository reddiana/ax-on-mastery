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

# IAM role for the Lambda function
resource "aws_iam_role" "create_opensearch_workspace_role" {
  name = "CreateOpenSearchWorkspaceRole"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
}

# TODO: 실제 운영 환경에서는 최소한의 권한만 부여할 것
resource "aws_iam_policy" "create_opensearch_workspace_role_policy" {
  name = "CreateOpenSearchWorkspaceRolePolicy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = "kms:*"
        Resource = ["*"]
      },
      {
        Effect   = "Allow"
        Action = ["dynamodb:*"]
        Resource = "*"
      },
      {
        Effect   = "Allow"
        Action = ["aoss:*"]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "create_opensearch_workspace_role_attachment" {
  role       = aws_iam_role.create_opensearch_workspace_role.name
  policy_arn = aws_iam_policy.create_opensearch_workspace_role_policy.arn
}

# VPC access policy for Lambda
resource "aws_iam_role_policy_attachment" "create_opensearch_workspace_role_lambda_basic_execution" {
  role       = aws_iam_role.create_opensearch_workspace_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# CloudWatch Logs access policy for Lambda
resource "aws_iam_role_policy_attachment" "create_opensearch_workspace_role_lambda_vpc_access_execution" {
  role       = aws_iam_role.create_opensearch_workspace_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# CloudWatch Log Group for Lambda
variable "log_retention_days" {
  default = 7
}

resource "aws_cloudwatch_log_group" "create_opensearch_workspace" {
  name              = "/aws/lambda/create-opensearch-workspace"
  retention_in_days = var.log_retention_days
}

resource "aws_security_group" "create_opensearch_workspace_sg" {
  name        = "create-opensearch-workspace-labmda-sg"
  description = "Security group for the Lambda function to create OpenSearch workspace"
  vpc_id      = var.vpc_id

  egress {
    description = "Allow all outbound traffic by default"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# # ZIP 파일 생성
# data "archive_file" "lambda_zip" {
#   type        = "zip"
#   source_file = "${path.module}/functions/create-workflow/create/index.py"
#   output_path = "${path.module}/functions/create-workflow/create/index.zip"
# }

# 디렉토리의 모든 파일의 해시를 계산하는 함수
locals {
  shared_code_dir = "${path.module}/../../shared/layers/python-sdk/python/genai_core"
  # 디렉토리 내 모든 파일의 해시를 연결하여 하나의 해시값 생성
  shared_code_hash = sha1(join("", [
    for f in fileset(local.shared_code_dir, "**/*") :
    filesha1("${local.shared_code_dir}/${f}")
  ]))
}

# 소스 코드 준비를 위한 로컬 실행
resource "null_resource" "prepare_create_opensearch_workspace_lambda_code" {
  triggers = {
    # Lambda 함수 코드 변경 감지
    lambda_file = filemd5("${path.module}/functions/create-workflow/create/index.py")
    # 공유 코드 디렉토리의 모든 파일 변경 감지
    shared_code = local.shared_code_hash
  }

  provisioner "local-exec" {
    command = <<EOF
      # 임시 디렉토리 생성
      mkdir -p ${path.module}/tmp_lambda

      # Lambda 함수 코드 복사
      cp ${path.module}/functions/create-workflow/create/index.py ${path.module}/tmp_lambda/

      # 공유 코드 디렉토리 복사
      cp -r ${path.module}/../../shared/layers/python-sdk/python/genai_core ${path.module}/tmp_lambda/
    EOF
  }
}

# 공유 코드와 Lambda 함수 코드를 함께 ZIP으로 패키징
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/tmp_lambda"
  output_path = "${path.module}/functions/create-workflow/create/create-opensearch-worksspace-lambda.zip"
  depends_on = [null_resource.prepare_create_opensearch_workspace_lambda_code]
}

# 임시 디렉토리 정리
resource "null_resource" "cleanup_temporary_create_opensearch_workspace_lambda_code" {
  triggers = {
    lambda_zip = data.archive_file.lambda_zip.output_path
  }

  provisioner "local-exec" {
    command = "rm -rf ${path.module}/tmp_lambda"
  }

  depends_on = [aws_lambda_function.create_opensearch_workspace]
}

resource "aws_lambda_function" "create_opensearch_workspace" {
  function_name    = "CreateOpenSearchWorkspace"
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  handler          = "index.lambda_handler"
  layers = [var.lambda_powertools_layer_arn, var.common_lambda_layer_arn]
  runtime          = var.python_runtime
  architectures = [var.lambda_architecture]
  role             = aws_iam_role.create_opensearch_workspace_role.arn
  vpc_config {
    subnet_ids = var.private_subnets
    security_group_ids = [aws_security_group.create_opensearch_workspace_sg.id]
  }
  logging_config {
    log_format = "JSON"
    log_group = aws_cloudwatch_log_group.create_opensearch_workspace.name
  }
  timeout = 900
  environment {
    variables = merge(
      var.default_environment_variables,
      {
        WORKSPACES_TABLE_NAME                = var.workspaces_table_name
        WORKSPACES_BY_OBJECT_TYPE_INDEX_NAME = var.workspaces_by_object_type_index_name
        OPEN_SEARCH_COLLECTION_NAME          = var.opensearch_collection_name
        OPEN_SEARCH_COLLECTION_ENDPOINT      = aws_opensearchserverless_collection.opensearch_vector.collection_endpoint
        OPEN_SEARCH_COLLECTION_ENDPOINT_PORT = "443"
      }
    )
  }
  depends_on = [aws_cloudwatch_log_group.create_opensearch_workspace]
}
