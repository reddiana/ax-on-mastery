#!/bin/bash

AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region)

aws xray put-resource-policy \
	--policy-name XRayResourcePolicy \
  --policy-document '{
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Principal": {
          "Service": "sns.amazonaws.com"
        },
        "Action": [
          "xray:PutTraceSegments",
          "xray:GetSamplingRules",
          "xray:GetSamplingTargets"
        ],
        "Resource": "*",
        "Condition": {
          "StringEquals": {
            "aws:SourceAccount": "'$AWS_ACCOUNT_ID'"
          },
          "StringLike": {
            "aws:SourceArn": "arn:aws:sns:'$AWS_REGION':'$AWS_ACCOUNT_ID':*"
          }
        }
      }
    ]
  }'
