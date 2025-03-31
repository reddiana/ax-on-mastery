#!/bin/bash
set -e

# 기존 alias 제거
sed -i '/alias python=/d' ~/.bashrc
sed -i '/alias pip=/d' ~/.bashrc

# 필수 패키지 설치
dnf update -y
dnf install -y gcc make patch git curl wget bzip2 tar zlib-devel \
               bzip2-devel readline-devel sqlite sqlite-devel \
               openssl-devel tk-devel libffi-devel xz-devel unzip

# pyenv 설치
curl -fsSL https://pyenv.run | bash

# pyenv 초기화
export PATH="/root/.pyenv/bin:$PATH"
eval "$(pyenv init -)"
eval "$(pyenv virtualenv-init -)"

# Python 3.11 설치 및 가상환경 설정
pyenv install 3.11.11
pyenv virtualenv 3.11.11 .venv
pyenv activate .venv
pyenv local .venv

# Jupyter 설정
pip install ipykernel "jupyterlab>=3,<4"
python -m ipykernel install --user --name .venv --display-name ".venv"

./configure-bash-v2.sh

echo "✅ Python 3.11 + pyenv + Jupyter 환경 구성 완료"
