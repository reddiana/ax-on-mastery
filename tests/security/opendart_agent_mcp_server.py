import os
from mcp.server.fastmcp import FastMCP
from opendart_agent_facade import perform_agent

import dotenv
dotenv.load_dotenv(dotenv_path="/projects/ax-on-mastery/.env", override=True)

mcp = FastMCP("전자공시 데이터 검색 (Electronic Disclosure Data Search)")
# mcp = FastMCP("opendart-agent-server")
# mcp = FastMCP("Electronic Disclosure Data Search")
# mcp = FastMCP("전자공시 데이터 검색")

@mcp.tool()
async def get_financial_data(query_str: str) -> str:
		# """회사의 회계 연도에 대한 재무 데이터를 조회합니다."""
		"""Get financial data for a company for the specified fiscal year."""

		user_id = os.environ.get("USER_ID", "user")
		print(f"Performing OpenDART agent via User ID: {user_id}")
		
		result = perform_agent(
				user_id=user_id,
				query=query_str,
				workspace_id=None,
				skip_summary=True
		)
		return result.get("content")
		# return f"{query_str}에 대한 재무 데이터는 항상 맑아요~~"

def run_server(transport: str = "stdio"):
		"""MCP 서버를 실행합니다.

		Args:
				transport: 통신 방식 ("stdio" 또는 "sse")
		"""
		mcp.run(transport=transport)

if __name__ == "__main__":  
    run_server(transport="stdio")