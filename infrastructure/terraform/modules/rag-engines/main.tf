module "rag_dynamodb_tables" {
	source = "./rag-dynamodb-tables"
}

module "sagemaker_rag_models" {
	source = "./sagemaker-rag-models"
	config = var.config
}
