# LLM 애플리케이션 보안 테스트

## 1. `OpenDART 에이전트` MCP 서버 테스트

1. 의존성 설치

```bash
cd /projects/ax-on-mastery
pip install -r tests/requirements.txt
```

2. (수행하지 않았을 경우) 환경 설정

프로젝트 루트에 위치한 `.env` 파일에 에이전트 구동에 필요한 환경 변수를 설정합니다.

```bash
cd /projects/ax-on-mastery

./setenv-append.sh
```

위와 같이 실행하면 아래 그림과 같은 내용이 `.env` 파일에 추가됩니다.

<img src="../../book/notebooks/images/day6-env.png" alt="env" />

3. `OpenDART 에이전트` MCP 서버 실행

```bash
cd /projects/ax-on-mastery/tests/security

python opendart_agent_mcp_server.py
```
<img src="../../book/notebooks/images/day6-opendart-mcp-server.png" alt="opendart-mcp-server" />

5. MCP Inspector로 테스트

```bash
npx @modelcontextprotocol/mcp-inspector
```

표시되는 `URL`에 접속하여 아래와 같이 `OpenDART 에이전트` MCP 서버에 연결하고 테스트합니다.

<img src="../../book/notebooks/images/day6-mcp-inspector-connect.png" alt="mcp-inspector-connect" />

<img src="../../book/notebooks/images/day6-mcp-inspector-tools-call.png" alt="mcp-inspector-tools-call" />

`Tool Result`를 복사한 후 `Perplexity (https://www.perplexity.ai/)` 등의 LLM 제공 애플리케이션에 붙여넣기하여 결과를 확인합니다.

<img src="../../book/notebooks/images/day6-mcp-inspector-tools-result-with-perplexity.png" alt="mcp-inspector-tools-result-with-perplexity" />

6. MCP 클라이언트 설정 - `VS Code`

앞서 구동된 MCP 서버에 연결하기 위해 `VS Code`에서 MCP 클라이언트를 설정하고 시작합니다.

  * `CTRL + SHIFT + P` (MacOS는 `CMD + SHIFT + P`) `Command Palette` > `Preferences: Open Remote Settings (JSON)` 선택

    <img src="../../book/notebooks/images/day6-vscode-command-palette.png" alt="command-palette" />

  * 아래와 같이 MCP 서버 설정을 추가하고 `Start` 버튼을 눌러 세션을 시작합니다. - (참고) 지금 `Start` 하지 않아도 다음 단계의 `VS Code`의 `Copilot` 채팅 기능에서 해당 MCP 서버의 툴을 호출하면 자동으로 세션이 시작됩니다.

    ```json
    {
        "mcp": {
            "servers": {
                "opendart-agent-mcp-server": {
                    "type": "sse",
                    "url": "http://localhost:8000/sse",
                }
            }
        }
    }
    ```

    <img src="../../book/notebooks/images/day6-vscode-mcp-server-start-session.png" alt="mcp-server" />

  * `Tools`이 식별됨을 확인합니다.

    <img src="../../book/notebooks/images/day6-vscode-mcp-server-tools.png" alt="mcp-server-tools" />

  * `Copilot` 채팅 창에서 `get_financial_data` 툴을 호출해 봅니다.<br>
    - `우리은행의 2024년 재무정보를 요약해 주세요.`

    <img src="../../book/notebooks/images/day6-vscode-copilot-chat-01.png" alt="copilot-chat" />
    
    <img src="../../book/notebooks/images/day6-vscode-copilot-chat-02.png" alt="copilot-chat" />
    
    <img src="../../book/notebooks/images/day6-vscode-copilot-chat-03.png" alt="copilot-chat" />

6. MCP 클라이언트 설정 - `Cursor AI`

유사한 과정을 거쳐 로컬에서 `Cursor AI`를 통하여 리모트의 `OpenDART 에이전트 MCP 서버`에 연결할 수 있습니다.

  * `Cursor Settings` > `MCP`에서 아래 부분을 추가합니다.

    <img src="../../book/notebooks/images/day6-cursor-mcp-server-01.png" alt="cursor-mcp-server-01" />
    
    <img src="../../book/notebooks/images/day6-cursor-mcp-server-02.png" alt="cursor-mcp-server-02" />


    ```json
    {
      "mcpServers": {
        "opendart-agent-mcp-server": {
          "type": "sse",
          "url": "http://localhost:8000/sse"
        }
      }
    }
    ```

  <img src="../../book/notebooks/images/day6-cursor-mcp-server-03.png" alt="cursor-mcp-server-03" />

  <img src="../../book/notebooks/images/day6-cursor-mcp-server-04.png" alt="cursor-mcp-server-04" />

  * `Cursor AI Chat` 창에서 질의를 수행해 봅니다.
    - `우리은행의 2024년 재무정보를 요약해 주세요.`

    <img src="../../book/notebooks/images/day6-cursor-ai-chat-01.png" alt="cursor-ai-chat-01" />

7. (작업 중) MCP 클라이언트 설정 - `Anthropic Claude Destkop`

🚨 (참고)
> `Anthropic Claude Desktop`은 아직 `SSE` MCP 서버를 지원하지 않으므로 이 단계는 현재 작업 중입니다.

유사하게 `Claude Desktop`에서도 `OpenDART 에이전트 MCP 서버`에 아래와 같이 연결할 수 있습니다.

> ✅ (참고)
> 로컬에서 실행 중인 `Claude Desktop`과 리모트에서 실행 중인 `OpenDART 에이전트 MCP 서버`를 연결하기 위해서는 `VS Code`의 `Port` 탭에서 `8000` 포트가 설정되어 있어야 합니다.<br>
> <img src="../../book/notebooks/images/day6-vscode-opendart-mcp-server-port.png" alt="vscode-port" />

  * `Settings` > `Developer` > `Edit Config`
  * `mcpServers`에 아래와 같이 추가합니다.

    ```json
    {
      "mcpServers": {
        "opendart-agent-mcp-server": {
          "type": "sse",
          "url": "http://localhost:8000/sse"
        }
      }
    }
    ```

    <img src="../../book/notebooks/images/day6-claude-mcp-server.png" alt="claude-mcp-server" />

  * `Claude Desktop`을 재실행하고 `OpenDART 에이전트 MCP 서버`의 `Tools`이 식별됨을 확인합니다.
