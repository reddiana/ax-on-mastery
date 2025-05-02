import os
import argparse
from mcp.server.fastmcp import FastMCP
from opendart_agent_facade import perform_agent

mcp = FastMCP("전자공시 데이터 검색 (Electronic Disclosure Data Search)")

@mcp.tool()
async def get_financial_data(query_str: str) -> str:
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
    parser = argparse.ArgumentParser(description="OpenDART 전자공시 에이전트 MCP 서버")
    parser.add_argument(
        "-e",
        "--env",
        type=str,
        default="../../.env",
        help=".env 파일의 경로 (기본값: ../../.env)",
    )
    args = parser.parse_args()
    print(f"Loading environment variables from {args.env}")
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=args.env, override=True)

    run_server(transport="sse")
