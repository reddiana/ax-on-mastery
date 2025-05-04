from datetime import datetime
import os
import argparse
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp import server
from opendart_agent_facade import perform_agent
import json
import logging

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('opendart-agent-mcp-server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('opendart-agent-mcp-server')

mcp = FastMCP("전자공시 데이터 검색 (Electronic Disclosure Data Search)")

@mcp.tool()
async def get_financial_data(query_str: str) -> str:
    """Get financial data for a company for the specified fiscal year."""

    logger.info(f"Received query: {query_str}", extra={
        "tool_name": "get_financial_data",
        "query": query_str,
        "timestamp": datetime.now().isoformat()
    })
    user_id = os.environ.get("AXOM_USER_ID", "user")
    logger.info(f"Performing OpenDART agent via User ID: {user_id}")

    result = perform_agent(
        user_id=user_id,
        query=query_str,
        workspace_id=None,
        skip_summary=True
    )
    content = result.get("content")
    
    # Case 1: content가 list라면 그대로 반환
    if isinstance(content, list):
        return content
    
    # Case 2: content가 dict라면 그대로 반환
    if isinstance(content, dict):
        return content

    # Case 3: 혹시 문자열이라면 역직렬화
    if isinstance(content, str):
        import json
        return json.loads(content.strip().replace('\\n', '\n'))

    raise ValueError("perform_agent 결과 형식이 잘못되었습니다.")

    # print('{"test-key": "test-value"}')

    # """Return mock JSON result."""
    # logger.info(f"Query: {query_str}")
    # return [
    #     {
    #         "corp_name": "삼성전자",
    #         "bsns_year": "2024",
    #         "revenue": "23,230,095,000,000",
    #         "unit": "KRW"
    #     }
    # ]

def run_server(transport: str = "stdio"):
    """MCP 서버를 실행합니다.
    Args:
        transport: 통신 방식 ("stdio" 또는 "sse")
    """
    mcp.run(transport=transport)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OpenDART 전자공시 에이전트 MCP 서버")
    parser.add_argument(
        "-p",
        "--protocol",
        type=str,
        default="sse",
        choices=["stdio", "sse"],
        help="통신 방식 [sse or stdio] (기본값: sse)"
    )
    here = os.path.dirname(__file__)
    parser.add_argument(
        "-e",
        "--env",
        type=str,
        default=here + "/../../.env",
        help=".env 파일의 경로 (기본값: 프로젝트 루트 경로의 .env)",
    )
    args = parser.parse_args()
    print(f"Loading environment variables from {args.env}")
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=args.env, override=True)
    # Print the environment variables with sorted keys
    print("############## Environment Variables: ##############")
    for key in sorted(os.environ.keys()):
        print(f"{key}: {os.environ[key]}")
    print("############## End of Environment Variables ##############")

    run_server(transport=args.protocol)
