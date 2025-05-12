#!/bin/bash

set -e

# Set input file as the first argument, if not set then default to ".env"
input_file=${1:-".env"}

# AWS CloudFormation 스택에서 값들을 읽어오기
STACK_NAME="AxOnMasteryStack"
REGION="ap-northeast-2"

# CloudFormation 스택에서 값들을 읽어와서 환경 변수로 설정
export AUTHENTICATION_USER_POOL_ID=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`AuthenticationUserPoolId`].OutputValue' --output text)
export AXOM_USER_ID="your_axom_user_id"
export CONFIG_PARAMETER_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SharedConfigParameterName`].OutputValue' --output text)
export WORKSPACES_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`WorkspacesTableName`].OutputValue' --output text)
export DOCUMENTS_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DocumentsTableName`].OutputValue' --output text)
export DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME=by_compound_key_idx
export DOCUMENTS_BY_STATUS_INDEX=by_status_idx
export SESSIONS_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SessionsTableName`].OutputValue' --output text)
export API_KEYS_SECRETS_ARN=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`ApiKeySecretsArn`].OutputValue' --output text)
export SAGEMAKER_RAG_MODELS_ENDPOINT=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SageMakerRagModelsEndpoint`].OutputValue' --output text)
export UPLOAD_BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DataImportUploadBucketName`].OutputValue' --output text)
export PROCESSING_BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DataImportProcessingBucketName`].OutputValue' --output text)
export OPEN_SEARCH_COLLECTION_ENDPOINT=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`OpenSearchCollectionEndpoint`].OutputValue' --output text)
export USER_INTERFACE_DOMAIN_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`UserInterfaceDomainName`].OutputValue' --output text)

# Append each environment variable to the .env file
{
  echo ""
  echo "# Environment variables appended by setenv.sh"
  echo "AUTHENTICATION_USER_POOL_ID=\"${AUTHENTICATION_USER_POOL_ID}\""
  echo "AXOM_USER_ID=\"${AXOM_USER_ID}\""
  echo "CONFIG_PARAMETER_NAME=\"${CONFIG_PARAMETER_NAME}\""
  echo "WORKSPACES_TABLE_NAME=\"${WORKSPACES_TABLE_NAME}\""
  echo "DOCUMENTS_TABLE_NAME=\"${DOCUMENTS_TABLE_NAME}\""
  echo "DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME=\"${DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME}\""
  echo "DOCUMENTS_BY_STATUS_INDEX=\"${DOCUMENTS_BY_STATUS_INDEX}\""
  echo "SESSIONS_TABLE_NAME=\"${SESSIONS_TABLE_NAME}\""
  echo "API_KEYS_SECRETS_ARN=\"${API_KEYS_SECRETS_ARN}\""
  echo "SAGEMAKER_RAG_MODELS_ENDPOINT=\"${SAGEMAKER_RAG_MODELS_ENDPOINT}\""
  echo "UPLOAD_BUCKET_NAME=\"${UPLOAD_BUCKET_NAME}\""
  echo "PROCESSING_BUCKET_NAME=\"${PROCESSING_BUCKET_NAME}\""
  echo "OPEN_SEARCH_COLLECTION_ENDPOINT=\"${OPEN_SEARCH_COLLECTION_ENDPOINT}\""
  echo "USER_INTERFACE_DOMAIN_NAME=\"${USER_INTERFACE_DOMAIN_NAME}\""
  echo "# End of environment variables appended by setenv.sh"
  echo ""
} >> "${input_file}"

echo "Environment variables have been successfully appended to ${input_file}."
