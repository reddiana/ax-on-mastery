#!/bin/bash

STACK_NAME="SageMakerResourcesStack"
REGION="us-west-2"

echo "Waiting for stack $STACK_NAME to complete..."

while true; do
    # 스택 상태 확인
    STATUS=$(aws cloudformation describe-stacks \
        --region $REGION \
        --stack-name $STACK_NAME \
        --query 'Stacks[0].StackStatus' \
        --output text)
    
    echo "Current status: $STATUS"
    
    # 완료 상태 확인
    if [ "$STATUS" = "CREATE_COMPLETE" ]; then
        echo "Stack creation completed successfully!"
        break
    elif [ "$STATUS" = "CREATE_FAILED" ] || [ "$STATUS" = "ROLLBACK_COMPLETE" ] || [ "$STATUS" = "ROLLBACK_FAILED" ]; then
        echo "Stack creation failed!"
        exit 1
    fi
    
    # 30초 대기
    sleep 30
done