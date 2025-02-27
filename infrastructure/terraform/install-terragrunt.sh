#!/bin/bash

# 최신 버전 다운로드
wget https://github.com/gruntwork-io/terragrunt/releases/download/v0.73.14/terragrunt_linux_amd64

# 실행 권한 부여
chmod +x terragrunt_linux_amd64

# /usr/local/bin으로 이동 (시스템 경로)
sudo mv terragrunt_linux_amd64 /usr/local/bin/terragrunt

# 설치 확인
terragrunt --version

