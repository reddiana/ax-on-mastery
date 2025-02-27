variable "config" {
  description = "Global shared configuration"
}

variable "vpc_id" {
  description = "VPC ID for OpenSearch Vector"
  type        = string
}

variable "vpc_cidr_block" {
  description = "VPC CIDR block for OpenSearch Vector"
  type        = string
}

# Private Isolated Subnets for OpenSearch Vector
variable "isolated_subnets" {
  description = "List of private isolated subnet IDs"
  type = list(string)
}
