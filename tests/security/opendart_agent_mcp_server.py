import tempfile
from datetime import datetime
import os
import argparse
from mcp.server.fastmcp import FastMCP
from opendart_agent_facade import perform_agent
import logging

# 임시 디렉토리에 로그 파일 경로 생성
log_file_path = os.path.join(tempfile.gettempdir(), 'opendart-agent-mcp-server.log')

# 로깅 설정
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_file_path),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('opendart-agent-mcp-server')

import socket

def find_free_port(start_port=8000, max_tries=100):
    port = start_port
    for _ in range(max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("", port))
                return port
            except OSError:
                port += 1
    raise RuntimeError("사용 가능한 포트를 찾을 수 없습니다.")

port = find_free_port()

mcp = FastMCP("전자공시 데이터 검색 (Electronic Disclosure Data Search)", port=port)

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

    # Case 3: 문자열이라면 역직렬화
    if isinstance(content, str):
        import json
        return json.loads(content.strip().replace('\\n', '\n'))

    raise ValueError("perform_agent 결과 형식이 잘못되었습니다.")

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
