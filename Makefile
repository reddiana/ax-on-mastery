APP_NAME:=ax-on-mastery

.PHONY: build

start-opendart-mcp-server:
	@echo "전자공시 OpenDART 시스템을 대신 호출해주는 MCP 서버를 시작합니다."
	@python tests/security/opendart_agent_mcp_server.py
