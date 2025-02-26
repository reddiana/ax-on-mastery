locals {
  sagemaker_embedding_models = [
    for model in var.config.rag.embeddingsModels : model
    if model.provider == "sagemaker"
  ]

  sagemaker_cross_encoder_models = [
    for model in var.config.rag.crossEncoderModels : model
    if model.provider == "sagemaker"
  ]
}

// TODO: Stop here to focus most crucial parts.
