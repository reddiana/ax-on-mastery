APP_NAME:=ax-on-mastery

.PHONY: build

deploy-with-sagemaker:
	@echo "SageMaker 커스텀 모델을 포함하여 배포합니다."
	@npm run deploy:with-sagemaker

start-opendart-mcp-server:
	@echo "전자공시 OpenDART 시스템을 대신 호출해주는 MCP 서버를 시작합니다."
	@python tests/security/opendart_agent_mcp_server.py

launch-mcp-inspector:
	@echo "MCP Inspector를 시작합니다."
	@npx @modelcontextprotocol/inspector

test-opendart-agent:
	@echo "OpenDART Agent를 테스트합니다."
	@python tests/security/opendart_agent_test.py
