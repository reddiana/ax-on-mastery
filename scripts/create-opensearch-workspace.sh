#!/bin/bash

AWS_REGION="ap-northeast-2"
# TODO: CloudFormation에서 얻어오기
APPSYNC_APP_ID="g5fs37jypfgutpv4o3c636h53a"
COGNITO_USER_POOL_ID="ap-northeast-2_SXAeHKiMI"
COGNITO_APP_CLIENT_ID=$(aws cognito-idp list-user-pool-clients --user-pool-id ap-northeast-2_SXAeHKiMI --region $AWS_REGION --query 'UserPoolClients[0].ClientId' --output text)

# 기본값 설정
WORKSPACE_NAME=""
USE_CUSTOM_LOADERS="false"

# 도움말 함수
show_help() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  --workspace-name NAME    Set workspace name (default: auto-generated)"
    echo "  --use-custom-loaders     Enable custom loaders (default: false)"
    echo "  --help                   Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 --workspace-name \"My-Workspace\""
    echo "  $0 --workspace-name \"My-Workspace\" --use-custom-loaders"
    echo "  $0 --use-custom-loaders"
}

# 명령행 인수 파싱
while [[ $# -gt 0 ]]; do
    case $1 in
        --workspace-name)
            WORKSPACE_NAME="$2"
            shift 2
            ;;
        --use-custom-loaders)
            USE_CUSTOM_LOADERS="true"
            shift
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            echo "❌ Error: Unknown option $1"
            show_help
            exit 1
            ;;
    esac
done

# 워크스페이스 이름이 설정되지 않은 경우 자동 생성
if [ -z "$WORKSPACE_NAME" ]; then
    WORKSPACE_NAME="My-Workspace-$(date +%Y%m%d-%H%M%S)"
    echo "Using generated workspace name: $WORKSPACE_NAME"
else
    echo "Using provided workspace name: $WORKSPACE_NAME"
fi

echo "Using custom loaders: $USE_CUSTOM_LOADERS"

# 필수 변수 확인
if [[ -z "$AWS_REGION" || -z "$APPSYNC_APP_ID" || -z "$COGNITO_USER_POOL_ID" || -z "$COGNITO_APP_CLIENT_ID" ]]; then
    echo "❌ Error: One or more required environment variables are not set:"
    echo "- AWS_REGION: ${AWS_REGION:-'(not set)'}"
    echo "- APPSYNC_APP_ID: ${APPSYNC_APP_ID:-'(not set)'}"
    echo "- COGNITO_USER_POOL_ID: ${COGNITO_USER_POOL_ID:-'(not set)'}"
    echo "- COGNITO_APP_CLIENT_ID: ${COGNITO_APP_CLIENT_ID:-'(not set)'}"
		echo "🙋🏻‍♀️ Possibly limited or no access permissions to AWS environment."
    exit 1
fi

echo "✅ All required variables are set"
echo "📕 Using the following information:"
echo "- AWS_REGION=$AWS_REGION"
echo "- APPSYNC_APP_ID=$APPSYNC_APP_ID"
echo "- COGNITO_USER_POOL_ID=$COGNITO_USER_POOL_ID"
echo "- COGNITO_APP_CLIENT_ID=$COGNITO_APP_CLIENT_ID"

# 사용자 입력 받기
# 환경변수에서 인증 정보 읽기 또는 사용자 입력 받기
USERNAME="${COGNITO_USERNAME}"
PASSWORD="${COGNITO_PASSWORD}"

if [ -z "$USERNAME" ]; then
    read -p "Cognito Username: " USERNAME
fi

if [ -z "$PASSWORD" ]; then
    read -s -p "Password: " PASSWORD
    echo
fi

# 입력값 검증
if [ -z "$USERNAME" ] || [ -z "$PASSWORD" ]; then
    echo "❌ Error: Username and password are required"
    echo "You can set them as environment variables:"
    echo "export COGNITO_USERNAME=your_username"
    echo "export COGNITO_PASSWORD=your_password"
    exit 1
fi

# AWS AppSync GraphQL URL 얻어오기
APPSYNC_ENDPOINT_URI=$(aws appsync get-graphql-api --api-id $APPSYNC_APP_ID --region $AWS_REGION --query 'graphqlApi.uris.GRAPHQL' --output text)
echo "Using AWS AppSync GraphQL URL: $APPSYNC_ENDPOINT_URI"

# Cognito에서 JWT 토큰 획득
echo "Getting JWT token from Cognito..."
AUTH_RESPONSE=$(aws cognito-idp initiate-auth \
  --region $AWS_REGION \
  --auth-flow USER_PASSWORD_AUTH \
  --client-id $COGNITO_APP_CLIENT_ID \
  --auth-parameters USERNAME=$USERNAME,PASSWORD=$PASSWORD \
  --query 'AuthenticationResult.IdToken' \
  --output text)

if [ "$AUTH_RESPONSE" == "None" ] || [ -z "$AUTH_RESPONSE" ]; then
  echo "Failed to get JWT token. Please check your credentials."
  exit 1
fi

echo "JWT token obtained successfully"

# JWT 토큰을 사용하여 GraphQL API 호출
echo "Calling GraphQL API..."
RESPONSE=$(curl -X POST \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $AUTH_RESPONSE" \
  -d @- \
  $APPSYNC_ENDPOINT_URI << EOF
{
  "query": "mutation CreateOpenSearchWorkspace(\$input: CreateWorkspaceOpenSearchInput!) { createOpenSearchWorkspace(input: \$input) { id name engine status embeddingsModelProvider embeddingsModelName chunkingStrategy hybridSearch createdAt updatedAt } }",
  "variables": {
    "input": {
      "name": "$WORKSPACE_NAME",
      "kind": "opensearch",
      "embeddingsModelProvider": "bedrock",
      "embeddingsModelName": "amazon.titan-embed-text-v2:0",
      "languages": ["ko", "en"],
      "useCustomLoaders": $USE_CUSTOM_LOADERS,
			"hybridSearch": true,
      "advancedRag": false,
      "chunkingStrategy": "recursive",
      "chunkingStrategyParameters": [
        {
          "key": "chunk_size",
          "value": "1000"
        },
        {
          "key": "chunk_overlap",
          "value": "200"
        }
      ]
    }
  }
}
EOF
)

echo "Response: $RESPONSE"

# jq를 사용하여 JSON 응답에서 id 추출
WORKSPACE_ID=$(echo "$RESPONSE" | jq -r '.data.createOpenSearchWorkspace.id // empty')

if [ -n "$WORKSPACE_ID" ] && [ "$WORKSPACE_ID" != "null" ]; then
    echo "✅ Workspace created successfully!"
    echo "WORKSPACE_ID: $WORKSPACE_ID"
else
    echo "❌ Failed to extract workspace ID from response"
    # 에러 메시지가 있는지 확인
    ERROR_MESSAGE=$(echo "$RESPONSE" | jq -r '.errors[0].message // empty')
    if [ -n "$ERROR_MESSAGE" ]; then
        echo "Error message: $ERROR_MESSAGE"
    fi
    exit 1
fi
