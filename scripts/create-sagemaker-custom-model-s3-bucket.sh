#!/bin/bash

BUCKET_NAME="ax-on-mastery-sagemaker-custom-model-ap-northeast-2"
REGION="ap-northeast-2"

# 버킷 생성
aws s3api create-bucket \
    --bucket ${BUCKET_NAME} \
    --region ${REGION} \
    --create-bucket-configuration LocationConstraint=${REGION}

# 퍼블릭 액세스 차단 설정 비활성화
aws s3api put-public-access-block \
    --bucket ${BUCKET_NAME} \
    --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false"

# 버킷 정책 설정
POLICY='{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "PublicReadAndList",
            "Effect": "Allow",
            "Principal": "*",
            "Action": [
                "s3:GetObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::'${BUCKET_NAME}'",
                "arn:aws:s3:::'${BUCKET_NAME}'/*"
            ]
        }
    ]
}'

aws s3api put-bucket-policy --bucket ${BUCKET_NAME} --policy "$POLICY"

echo "Bucket created and configured successfully!"
