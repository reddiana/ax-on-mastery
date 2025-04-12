#!/bin/bash

#!/bin/bash

# AWS CloudFormation 스택에서 값들을 읽어오기
STACK_NAME="AxOnGeneralStack"
REGION="ap-northeast-2"

# 환경 변수 설정
export TZ="Asia/Seoul"
export AWS_REGION="ap-northeast-2"
export AWS_DEFAULT_REGION="ap-northeast-2"

# CloudFormation 스택에서 값들을 읽어와서 환경 변수로 설정
export CONFIG_PARAMETER_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SharedConfigParameterName`].OutputValue' --output text)
export WORKSPACES_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`WorkspacesTableName`].OutputValue' --output text)
export DOCUMENTS_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DocumentsTableName`].OutputValue' --output text)
export SESSIONS_TABLE_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SessionsTableName`].OutputValue' --output text)
export API_KEYS_SECRETS_ARN=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`ApiKeySecretsArn`].OutputValue' --output text)
export SAGEMAKER_RAG_MODELS_ENDPOINT=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`SageMakerRagModelsEndpoint`].OutputValue' --output text)
export UPLOAD_BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DataImportUploadBucketName`].OutputValue' --output text)
export PROCESSING_BUCKET_NAME=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`DataImportProcessingBucketName`].OutputValue' --output text)
export OPEN_SEARCH_COLLECTION_ENDPOINT=$(aws cloudformation describe-stacks --stack-name $STACK_NAME --region $REGION --query 'Stacks[0].Outputs[?OutputKey==`OpenSearchCollectionEndpoint`].OutputValue' --output text)

# 상수 값 설정
export DOCUMENTS_BY_COMPOUND_KEY_INDEX_NAME="by_compound_key_idx"
export DOCUMENTS_BY_STATUS_INDEX="by_status_idx"
export LANGSMITH_TRACING="false"
export LANGSMITH_ENDPOINT="https://api.smith.langchain.com"
export LANGSMITH_PROJECT="ax-on-mastery"

# 수동 설정이 필요한 값들은 기본값으로 설정
export AXOM_USER_ID="<Set as needed>"
export OPENAI_API_KEY="<Set as needed>"
export LANGSMITH_API_KEY="<Set as needed>"
export WORKSPACE_ID="<Set as needed>"

# envsubst를 사용하여 .env 파일 생성
envsubst < .env.subst > .env

echo "Environment variables have been set and .env file has been created."
