module "rag_dynamodb_tables" {
	source = "./rag-dynamodb-tables"
}

module "sagemaker_rag_models" {
	source = "./sagemaker-rag-models"
	config = var.config
}

module "opensearch-vector" {
	source = "./opensearch-vector"
	vpc_id = var.vpc_id
	vpc_cidr_block = var.vpc_cidr_block
	isolated_subnets = var.isolated_subnets
}
