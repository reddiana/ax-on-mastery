variable "opensearch_collection_name" {
  description = "The name of OpenSearch Serverless collection"
  type = string
  default = "genaichatbot-workspaces"
}

variable "vpc_id" {
  description = "VPC ID"
  type = string
}

variable "vpc_cidr_block" {
  description = "VPC CIDR block"
  type = string
}

# Private Isolated Subnets for OpenSearch Vector
variable "isolated_subnets" {
  description = "List of private isolated subnet IDs"
  type        = list(string)
}

variable "opensearch_collection_allow_from_public" {
  description = "Allow public access to OpenSearch collection"
  type        = bool
  default     = true
}

variable "opensearch_dashboard_allow_from_public" {
  description = "Allow public access to OpenSearch daashboard"
  type        = bool
  default     = true
}
