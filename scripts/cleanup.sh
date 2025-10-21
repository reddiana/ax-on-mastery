#!/bin/bash

#docker system prune -af
#docker system prune --volumes -f

echo '디스크 정리 시작...'
# VS Code 로그 정리 (7일 이상 된 것)
find ~/.vscode-server/data/logs -type f -mtime +7 -delete 2>/dev/null || true
# 임시 파일 정리
sudo rm -rf /tmp/* 2>/dev/null || true
# Docker 정리
docker system prune -f 2>/dev/null || true
docker system prune --volumes -f || true
# 패키지 캐시 정리
sudo yum clean all 2>/dev/null || true
echo '디스크 정리 완료'
df -h /projects
