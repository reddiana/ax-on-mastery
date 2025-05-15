#!/bin/bash

# Sentence Transformers 모델 다운로드 및 S3 업로드
huggingface-cli download "sentence-transformers/all-MiniLM-L6-v2" --local-dir ./all-MiniLM-L6-v2
aws s3 cp ./all-MiniLM-L6-v2 s3://ax-on-mastery-sagemaker-custom-model-ap-northeast-2/all-MiniLM-L6-v2/ --recursive

# MS MARCO 모델 다운로드 및 S3 업로드
huggingface-cli download "cross-encoder/ms-marco-MiniLM-L12-v2" --local-dir ./ms-marco-MiniLM-L12-v2
aws s3 cp ./ms-marco-MiniLM-L12-v2 s3://ax-on-mastery-sagemaker-custom-model-ap-northeast-2/ms-marco-MiniLM-L12-v2/ --recursive

# Dongjin-kr/ko-reranker 모델 다운로드 및 S3 업로드
huggingface-cli download "Dongjin-kr/ko-reranker" --local-dir ./ko-reranker
aws s3 cp ./ko-reranker s3://ax-on-mastery-sagemaker-custom-model-ap-northeast-2/ko-reranker/ --recursive

