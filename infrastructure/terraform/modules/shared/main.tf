locals {
  vpc_cidr = var.vpc_cidr_block
  azs = ["ap-northeast-2a", "ap-northeast-2c"]
}

module "vpc" {
  source = "terraform-aws-modules/vpc/aws"
  version = "5.19.0"

  # Basic information
  name = "AXOG-VPC"
  cidr = var.vpc_cidr_block

  igw_tags = {
    Name = "AXOG-IGW"
  }

  azs = local.azs

  # 자동 CIDR 할당
  public_subnets = [
    for index in range(length(local.azs)) :
    cidrsubnet(local.vpc_cidr, 8, index)
  ]

  private_subnets = [
    for index in range(length(local.azs)) :
    cidrsubnet(local.vpc_cidr, 8, index + length(local.azs))
  ]

  # Isolated subnets.
  database_subnets = [
    for index in range(length(local.azs)) :
    cidrsubnet(local.vpc_cidr, 8, index + (2 * length(local.azs)))
  ]
  create_database_subnet_route_table = true

  enable_nat_gateway     = true
  single_nat_gateway     = true
  one_nat_gateway_per_az = false
  reuse_nat_ips          = false
  nat_gateway_tags = {
    Name = "AXOG-NAT-Gateway"
  }

  enable_dns_support   = true
  enable_dns_hostnames = true

  public_subnet_tags = {
    "Name" = "AXOG-Subnet-Public"
    "Type" = "Public"
  }
  private_subnet_tags = {
    "Name" = "AXOG-Subnet-Private"
    "Type" = "Private"
  }
  database_subnet_tags = {
    "Name" = "AXOG-Subnet-Isolated"
    "Type" = "Isolated"
  }

  # Private 서브넷을 위한 라우팅 테이블 설정
  manage_default_route_table = true
  default_route_table_tags = { Name = "AXOG-RT-Default" }
  public_route_table_tags = { Name = "AXOG-RT-Public" }
  private_route_table_tags = { Name = "AXOG-RT-Private" }
  database_route_table_tags = { Name = "AXOG-RT-Isolated" }

  map_public_ip_on_launch = true

  tags = {
    Name = "AXOG-VPC"
  }
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id          = module.vpc.vpc_id
  service_name    = "com.amazonaws.${var.region}.s3"
  route_table_ids = module.vpc.database_route_table_ids

  tags = {
    Name = "S3 VPC Endpoint"
  }
}

resource "aws_vpc_endpoint" "dynamodb" {
  vpc_id          = module.vpc.vpc_id
  service_name    = "com.amazonaws.${var.region}.dynamodb"
  route_table_ids = module.vpc.database_route_table_ids

  tags = {
    Name = "DynamoDB VPC Endpoint"
  }
}
