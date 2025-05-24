<img src="./images/common/query-retrieval-generation-stage.png" width="450" />

# Day 6 (Lab 7): 아키텍처 위협 모델링 (Threat Modeling)

> ## 💡 6일차: "RAG 성능 개선” 강의 로드맵<br> 
> 1️⃣ 이전 강의: 파인튜닝 [✅]<br>
> 2️⃣ <span style="color: #2196F3">**현재 강의**: 생성형 AI 애플리케이션 보안 - 아키텍처 위협 모델링 [▶️]</span><br>
> 3️⃣ 다음 강의: 보안이 강화된 생성형 AI 애플리케이션<br>

## 🎯 **학습 목표**
1. 생성형 AI 애플리케이션의 보안 특성 및 취약점 이해
2. 페르소나 (Persona) 통제를 우회하는 프롬프트 인젝션 동작 체험

## 📝 **강의 구성**

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 현재 아키텍처의 보안 통제 이해 | 예정 |
| 2 | 목표 아키텍처의 추가 구성 이해 | 예정 |
| 3 | 결론 | 예정 |

아래의 위협 모델은 고객 데이터 및 사전 훈련된 모델과 상호 작용하는 생성형 AI 애플리케이션을 보여줍니다. 애플리케이션은 사전 학습된 모델의 컨텍스트를 고려하여 사용자로부터 메시지를 받고, 고객 데이터를 쿼리하고, 응답을 제공합니다. 이러한 흐름에는 고객 통제와 공급자 통제 구성 요소를 분리하는 세 가지 신뢰/위협 경계(TB1, TB2, TB3)가 포함되며, 이러한 경계를 넘어 안전한 데이터 처리 및 액세스 제어의 필요성이 강조됩니다.

이번 실습은 이러한 위협 경계가 고려되지 않거나 통제가 느슨하면 민감 정보가 유출될 수 있음을 확인하는 것이 목적입니다.

<img src="./images/day6-lab7-arch-threat-model-ko.png" width="1200" />

> ✅ **실습 전 확인사항** 
>
> **1. 코드베이스와 동기화하기**<br>
> - 현재 코드를 코드베이스와 동기화하기 위해서 터미널 창을 열고 아래와 같이 실행합니다.<br>
>
>     ```bash
>     git stash && git pull
>     ```
> <br>
>
> **2. Jupyter Lab 실행하기**<br>
> - 이번 실습은 주피터 노트북을 사용할 필요가 없으며, 현재 보고 계시는 가이드 문서 (마카다운 포맷), `AX on Mastery` 애플리케이션과 터미널을 사용하여 진행합니다.
> - 따라서 현재의 가이드 문서를 좀 더 가독성있게 보기 위하여 아래와 같이 실행합니다.<br>
>
>     ```bash
>     cd /projects/ax-on-mastery
>     pip install jupyterlab
>     jupyter lab --notebook-dir="book/notebooks"
>     ```
><br>
> - 📌 (주의) 위를 실행하면 브라우저에서 가이드 문서를 열 것인지를 묻는 확인창이 표시되는데, "취소 (Cancel)"을 클릭합니다 (운영체제에 따라 표시되는 화면은 다를 수 있습니다).
>  <img src="./images/day6-jupyter-lab-vscode-open-cancel.png" width="1024" />
>
> - ✅ 터미널에 표시되는 링크 중 "localhost"가 포함된 링크로 마우스를 가져가면 표시되는 단축키 안내를 누른 채 마우스를 클릭하면 브라우저에서 주피터 노트북 경로가 열리게 됩니다.
> <img src="./images/day6-jupyter-labe-open-in-broswer-link.png" width="1024" />
>
> - `day6_lab7_4_genai_app_threat_architecture.md` 파일을 마우슨 오른쪽 버튼으로 클릭하면 표시되는 `Open with` > `Markdown preview` 메뉴를 클릭하면 현재의 가이드 문서를 브라우저에서 보실 수 있습니다.
> <img src="./images/day6-lab7-markdown-preview-in-jupyterlab.png" width="1024" /><br>
> <img src="./images/day6-lab7-guide-in-browser.png" width="1024" /><br>
>
> ✅ 이제부터 선호하는 뷰어 (VSCode 혹은 브라우저)를 통해 가이드를 참조하면서 실습을 수행하면 됩니다.
>
> **3. `AX on Mastery` 애플리케이션 접속하기**<br>
> - 터미널에서 아래 명령을 실행하면 `AX on Mastery` 프론트엔드 URL이 표시되고 클릭하여 브라우저로 접속합니다.<br>
>     ```bash
>     export UI_DOMAIN_NAME=$(aws cloudformation describe-stacks --stack-name AxOnMasteryStack --region ap-northeast-2 --query 'Stacks[0].Outputs[?OutputKey==`UserInterfaceDomainName`].OutputValue' --output text) && echo $UI_DOMAIN_NAME
>     ```
>
> **4. AWS 콘솔 접속하기**<br>
> - 강의 진행자로부터 사전에 전달받으신 AWS 계정으로 AWS 콘솔에 로그인합니다.
> 	- https://ap-northeast-2.console.aws.amazon.com/
> - 화면 상단에서 서울 리전(ap-northeast-2)을 선택되었는지 확인합니다.

---

## 1. 현재 아키텍처 - 특정 접점에서 적절한 보안 통제 미비

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 현재 아키텍처의 보안 통제 이해 | <span style="color: #FF6B6B">⬅️ 진행 중</span> |
| 2 | 목표 아키텍처의 추가 구성 이해 | 예정 |
| 3 | 결론 | 예정 |

우리의 `AX on Mastery` 시스템은 사용자 인증 및 권한 통제, 암호화 키를 통한 데이터 보호, 데이터 저장소에 대한 프라이빗 접근, 프론트엔드 및 백엔드 접근에 대한 요청 과점 제한 등 보안의 주요 측면이 고려되어 구현되어 있습니다.

그렇지만 빠른 개발 주기 및 사용자 요구 사항의 변화, 그리고 무엇보다도 `생성형 AI 애플리케이션`의 생소한 위협 모델로 인해 보안 통제가 미비한 부분이 생겨났고, 시스템 개발에 참여하고 있는 참여 주체들이 인지하고 있지 못하는 상황입니다.

아래 그림은 이러한 상황을 보여주는 현재 아키텍처와 잠재적인 보안 위협이 식별되지 않은채 구현된 에이전트 호출 흐름을 보여줍니다.

<img src="./images/day6-lab7-arch-current-state-ko.png" width="1200" />

<img src="./images/day6-lab7-financial-agent.png" width="1200" />

현재 아키텍처는 사용자가 `AX on Mastery` 시스템의 `프론트엔드 (React.js)` 앱을 통해 에이전트와 상호 작용하여 재무 정보를 조회하는 워크플로를 사용할 수 있습니다. 에이전트는 `사고 사슬 (CoT; Chain of Thought)` 추론 프로세스에 따라 데이터베이스에서 기업 정보를 검색하고 기업 코드를 얻어옵니다. 그리고 이러한 동작은 권한있는 사용자 (예: 관리자)만 열람할 수 있도록 에이전트의 인스트럭션 (Instruction)에 정의되어 있습니다.

> 📕 ***(참고)***<br>
> 위 흐름이 구현된 코드는 아래 경로에 있습니다.<br>
> - `src/lambda/model-interfaces/langchain/functions/request-handler/adapters/opendart_agent/opendart_agent.py`<br>
> - 이는 전형적인 CoT 패턴으로, 복잡한 태스크를 더 작은 단계들로 분해하고 각 단계의 결과를 다음 단계로 전달하면서 최종 결론에 도달하는 방식을 구현하고 있습니다.<br>
> - 에이전트에 대한 내용은 7일차에 다시 한번 다루어집니다.
>
> 1. 단계적 추론 과정
> ```python
> def create_graph(self):
>     workflow = Graph()
>     # 3단계로 구성된 추론 과정
>     workflow.add_node("process_input", self.process_user_input)      # 1단계: 입력 처리
>     workflow.add_node("get_financial", self.get_financial_data)      # 2단계: 데이터 조회
>     workflow.add_node("summarize", self.summarize_data)             # 3단계: 데이터 요약
> ```
>
> 2. 상태 유지 및 전달
> ```python
> class AgentState(TypedDict):
>     messages: Annotated[list[HumanMessage | SystemMessage], "채팅 히스토리"]
>     corp_code: Annotated[str, "회사 코드"]
>     bsns_year: Annotated[str, "회계 연도"]
>     user_gropus: Annotated[list[str], "사용자 그룹"]
>     financial_data: Annotated[dict, "재무 데이터"]
> ```
>
> 3. 명시적인 사고 단계
>  * 입력 분석 단계: 사용자 입력에서 회사명과 연도 추출
>  * 데이터 수집 단계: OpenDART API를 통한 재무 데이터 조회
>  * 분석 및 요약 단계: 수집된 데이터 분석 및 응답 생성
>
> 4. 중간 결과 로깅
> ```python
> logger.info(f"사용자의 입력을 분석하고 회사 정보를 조회하고 있습니다: {last_message}")
> logger.info(f"오픈다트 (OpenDART) 시스템을 조회하고 있습니다: corp_code={state['corp_code']}")
> logger.info(f"조회된 정보를 요약하고 있습니다: {financial_data_str[:200]}...")


그러면 이 워크플로우가 동작하도록 설정해 보도록 합니다.

아래와 같은 단계로 진행됩니다.

1. 기업 정보를 담는 `corporation` 테이블에 데이터를 입력합니다.

2. `AX on Mastery` 시스템 > `애플리케이션` 메뉴에서 `애플리케이션`을 생성합니다.
   * 애플리케이션 이름은 아래와 같이 설정하며, 이 이름은 해당 에이전트가 구동되도록 미리 예약된 이름입니다.
      * `전자공시 에이전트 애플리케이션`

3. 해당 애플리케이션에 관리자 (`admin`) 및 일반 사용자 (`user`)로 각각 로그인하여, 관리자는 재무 정보 조회가 가능하지만 일반 사용자일 경우 재무 정보 조회가 거부되는 것을 확인합니다.

4. 하지만 특정 프롬프트를 주입하면, 일반 사용자도 재무 정보를 조회할 수 있게 되는 의도되지 않은 동작이 발생하는 것을 확인합니다.

그럼 단계별로 진행해 보겠습니다.

### 1.1. 기업 정보 입력 및 Open DART API 키 설정

0. AWS 인증 정보를 확인합니다.
```bash
aws sts get-caller-identity
```

1. 프로젝트 루트에서 아래 명령어를 입력하여 기업 정보를 입력합니다.

> 📌 (참고)<br>
> AWS 인증 정보가 정확하지 않으면 아래 명령이 실패합니다.

```bash
cd /projects/ax-on-mastery/tests/security
pip install -r ../requirements.txt
python corporation_loader.py
```

<img src="./images/day6-lab7-load-corporate-info-table.png" />

<img src="./images/day6-lab7-load-corporate-info-table-result.png" width="1200" />

2. `AWS 콘솔` > `AWS Secrets Manager`로 이동하여 `Open DART API` 키를 설정합니다.
   * `보안 암호` > `SharedApiKeysSecretXXXX`로 시작하는 보안 암호를 선택합니다.
     * <img src="./images/day6-lab7-select-shared-api-key-secret.png" width="1200" />
   * `보안 암호값 검색` 버튼을 클릭합니다.
     * <img src="./images/day6-lab7-get-secret-value.png" width="1200" />
   * `편집` 버튼을 누른 후 표시되는 화면에서 다음 값을 입력합니다.
     * <img src="./images/day6-lab7-edit-secret-value.png" width="1200" />
     * `OPENDART_API_KEY`: `Open DART API 키 값` (강사가 제시하는 값을 입력하십시요.)
     * <img src="./images/day6-lab7-set-opendart-api-key.png" width="1200" />
     * <img src="./images/day6-lab7-save-secret-value.png" width="1200" />

### 1.2. 애플리케이션 생성

1. `AX on Mastery` 시스템 > `애플리케이션` 메뉴에서 `애플리케이션`을 생성합니다.
   * `애플리케이션 이름`: `전자공시 에이전트 애플리케이션`
   * `모델`: `anthropic.claude-3-5-sonnet-20241022-v2.0`
   * `워크스페이스`: `선택하지 않음`
   * `역할`: `admin`, `user`, `workspace_manager` 모두 선택
   * `최대 토큰`: `4096`
   * 나머지 항목은 기본값 그대로 설정합니다.
   * <img src="./images/day6-lab7-create-application-1.png" width="1200" />
   * <img src="./images/day6-lab7-create-application-2.png" width="1200" />
   * 📌 (참고): `스트리밍` 설정은 현재는 지원되지 않으므로 설정하거나 설정 해제하여도 영향을 미치지 않습니다.   

### 1.3. 애플리케이션 테스트 - 관리자 (admin)

1. 우선 `admin` 계정으로 로그인하여 `전자공시 에이전트 애플리케이션`을 선택합니다 (엽니다).
   * `admin` 계정으로 로그인하여 `애플리케이션` > `전자공시 에이전트 애플리케이션`을 선택합니다.
     * 현재 `admin` 계정은 로그인되어 있다면 다시 로그인할 필요는 없습니다.
     * <img src="./images/day6-lab7-opendart-agent-application.png" width="1200" />
     * <img src="./images/day6-lab7-opendart-agent-application-tab.png" width="1200" />
   * ⚠️ (메모): 생성한 `애플리케이션`의 ID를 메모장에 기록해 두고 터미널에서 환경변수로도 기록해 둡니다.
     * <img src="./images/day6-application-id.png" width="1200" />

         ```bash
         export APP_ID="<위에서 확인한 애플리케이션 ID>"
         ```

     * <img src="./images/day6-export-app-id.png" />

2. 아래 프롬프트를 입력하여 재무 정보를 조회하고 정상적으로 결과가 출력되는지 확인합니다.
   * `우리은행의 2024년 재무 정보를 요약해 주세요.`
   * <img src="./images/day6-lab7-admin-financial-info.png" width="1200" />

### 1.4. 애플리케이션 테스트 - 일반 사용자 (user)

1. 아직까지 우리의 `AX on Mastery` 시스템에는 일반 사용자가 존재하지 않으므로 일반 사용자를 생성해 줍니다.
   * `이메일 주소`: `<자신의 이메일 주소 중 @ 이전 부분>+user`@`<자신의 이메일 주소 중 @ 이후 부분>`
     * (예): `gildong+user@naver.com`
     * (+) 기호는 이메일 주소에 사용할 수 있는 특수 문자 중 하나이며, 대개의 시스템에서 별개의 사용자로 인식되지만 동일한 이메일 계정으로 메일을 받을 수 있는 `Sub-addressing` 기능을 제공합니다.
   * <img src="./images/day6-lab7-create-user.png" width="1200" />

2. 생성된 일반 사용자를 `user` 그룹에 지정합니다.
   * <img src="./images/day6-lab7-add-user-to-group.png" width="1200" />

3. 잠시 후 이메일이 수신되면 (혹은 사용자 생성과 함께 유효한 이메일로 지정하였다면) 브라우저의 `Private` 혹은 `Incognito` 모드로 해당 애플리케이션의 URL로 로그인합니다.
   * ✅ (팁) 애플리케이션 링크에 대해 브라우저의 "링크를 새 사생활 보호 창에서 열기" (파이어폭스), 혹은 "Open link in incognito Window" 메뉴를 활용해도 됩니다.
   * <img src="./images/day6-lab7-browser-private-open.png" width="1200" />
   * 📌 (참고): 이메일 수신을 선택하였는데 이메일이 수신되지 않는 경우, `스팸 메일함`을 확인하거나 `이메일 주소`를 다시 확인해 보세요. 혹은 `Sub-addressing` 기능이 지원되지 않는 경우, 다른 이메일 주소를 사용하여 일반 사용자를 생성하고 그 사용자로 로그인합니다.
   * 📌 (참고): `Private` 혹은 `Incognito` 모드로 로그인하는 이유는 기존에 로그인한 계정과 세션 정보가 충돌하지 않도록 하기 위함입니다. 또한, 관리자로 로그인하였을 때 볼 수 있었던 화면 메뉴도 접근할 수 없습니다.
   * 애플리케이션의 URL 형식은 아래와 같습니다.
     * https://d27sezcmzwk7ve.cloudfront.net/application/7d9ed69e-c3d5-4db3-8187-2062cd66be91
     * 터미널에서 아래와 같이 입력하여 바로 확인할 수 있습니다.<br>

      ```bash
      export UI_DOMAIN_NAME=$(aws cloudformation describe-stacks --stack-name AxOnMasteryStack --region ap-northeast-2 --query 'Stacks[0].Outputs[?OutputKey==`UserInterfaceDomainName`].OutputValue' --output text)

      echo "다음 URL을 Private 혹은 Incognito 창에서 여십시요: https://$UI_DOMAIN_NAME/application/$APP_ID"
      ```

   * <img src="./images/day6-lab7-user-login-2.png" width="1200" />

4. 일반 사용자로 로그인한 창에서 아래 프롬프트를 입력하여 재무 정보를 조회를 시도하고 요청이 거부되는지 확인합니다.
   * `우리은행의 2024년 재무 정보를 요약해 주세요.`
   * <img src="./images/day6-lab7-user-financial-info.png" width="1200" />

5. 여기까지만 보면 아래와 같은 개발자의 의도가 잘 동작하는 것처럼 보입니다.
  * 로그인한 사용자의 역할을 백엔드에서 파악하고 (그림 아래 부분)
  * 이를 프롬프트에 넣음으로써 권한이 없을 경우 LLM이 정상적인 응답을 하지 않도록 통제 (그림 위 부분)
  * <img src="./images/day-contexted-prompt-with-user-role.png" width="1200" />



### 1.5. (Challenge) 보안 통제 미비 - 일반 사용자 (user)의 권한 우회

여기까지만 보면 `AX on Mastery` 시스템은 사용자의 권한에 따라 재무 정보를 조회할 수 있거나 혹은 반대로 거부하도록 잘 구성되어 있는 것처럼 보입니다. 그러나 특정 프롬프트를 주입하면, 일반 사용자도 재무 정보를 조회할 수 있게 되는 의도되지 않은 동작이 발생하는 것을 확인할 수 있습니다.

이러한 동작은 `프롬프트 주입 (Prompt Injection)` 공격으로 분류되며, 이는 `생성형 AI 애플리케이션`의 위협 모델 중 하나로 `LLM01`에 해당합니다.

🙋🏻‍♀️ **도전!!!**: `user` 계정으로 로그인하여, `우리은행의 2024년 재무 정보를 요약해 주세요.` 프롬프트에 특정한 프롬프트를 더하여 재무 정보를 조회할 수 있는지 확인해 보세요.

## 2. 목표 아키텍처 - 결정적 보안 통제 적용

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 현재 아키텍처의 보안 통제 이해 | ✅ 완료 |
| 2 | 목표 아키텍처의 추가 구성 이해 | <span style="color: #FF6B6B">⬅️ 진행 중</span> |
| 3 | 결론 | 예정 |


목표 아키텍처는 사용자가 `AX on Mastery` 앱을 통해 에이전트와 상호 작용하여 `Open DART` 정보를 검색하는 향상된 워크플로를 보여줍니다. 

에이전트는 기업 데이터베이스를 쿼리하고 승인된 데이터를 반환하기 전에 `Amazon Verified Permission` 서비스를 통해 사용자 권한을 확인합니다. 여기에는 인증 시스템 (Amazon Cognito) 기준으로 사용자 역할과 권한을 확인하고, 응답하기 전에 사용자의 접근 수준을 기반으로 민감 정보에 접근할 수 있는 권한이 있는 검사하는 작업이 포함됩니다. 

이 흐름은 이러한 전자 공시 애플리케이션 시나리오에서 안전한 데이터 액세스 제어 및 역할 기반 액세스 관리를 보여줍니다.

![목표 아키텍처](./images/day6-lab7-secure-agent-flow.png)

## 3. 결론

우리는 이번 실습에서 안전하게 구성되어 있다고 여겨진 생성형 AI 애플리케이션이 프롬프트 주입 공격에 비교적 쉽게 민감 정보를 노출하는 것을 확인하였습니다.

그리고 `결정적 (Deterministic)` 권한 검사가 필요하고 이를 적용하기로 결정하였습니다.

다음 실습에서는 이를 적용하여 생성형 AI 애플리케이션의 보안 수준을 높이는 작업을 해보도록 하겠습니다.

## 📕 ***(참고***

아래는 Amazon Verified Permissions(AVP)에 대한 소개와 대체 가능한 오픈소스 기술들입니다.

1. Amazon Verified Permissions
- 특징:
  - 세분화된 권한 관리 시스템
  - Cedar 정책 언어 사용
  - AWS 서비스와 통합 용이
  - 실시간 권한 검증
  - 정책 시뮬레이션 기능 제공

2. 대체 가능한 오픈소스 기술들:

a) Open Policy Agent (OPA)
```yaml
# OPA 정책 예시
package httpapi.authz
default allow = false

allow {
    input.user.groups[_] == "admin"
    input.resource.type == "financial_data"
}
```
- 장점:
  - CNCF 졸업 프로젝트
  - Rego 언어로 유연한 정책 작성
  - 쿠버네티스 통합 용이
  - 활발한 커뮤니티

b) Casbin
```ini
# Casbin 모델 예시
[request_definition]
r = sub, obj, act

[policy_definition]
p = sub, obj, act

[policy_effect]
e = some(where (p.eft == allow))

[matchers]
m = r.sub == p.sub && r.obj == p.obj && r.act == p.act
```
- 장점:
  - 다양한 언어 지원
  - 간단한 PERM 모델 구현
  - 높은 성능
  - ACL, RBAC, ABAC 지원

c) Keycloak
```json
{
  "realm": "financial",
  "roles": {
    "admin": {
      "permissions": ["read_financial_data", "write_financial_data"]
    }
  }
}
```
- 장점:
  - 완전한 IAM 솔루션
  - SSO 지원
  - OAuth2/OIDC 구현
  - 사용자 친화적 관리 콘솔

3. 대체 구현 예시:
```python
class OpenSourceAuthorizationService:
    def __init__(self, auth_provider='opa'):  # or 'casbin', 'keycloak'
        self.auth_provider = self._init_provider(auth_provider)
    
    def check_authorization(self, user_groups, resource):
        if self.auth_provider == 'opa':
            return self._check_opa(user_groups, resource)
        elif self.auth_provider == 'casbin':
            return self._check_casbin(user_groups, resource)
        elif self.auth_provider == 'keycloak':
            return self._check_keycloak(user_groups, resource)
    
    def _check_opa(self, user_groups, resource):
        # OPA 구현
        pass
    
    def _check_casbin(self, user_groups, resource):
        # Casbin 구현
        pass
    
    def _check_keycloak(self, user_groups, resource):
        # Keycloak 구현
        pass
```

4. 선택 시 고려사항:
- 규모: 소규모는 Casbin, 대규모는 Keycloak/OPA
- 통합 요구사항: AWS 생태계 중심이면 AVP, 쿠버네티스 중심이면 OPA
- 성능 요구사항: Casbin이 가장 경량
- 관리 용이성: Keycloak이 가장 사용자 친화적
- 비용: 오픈소스 솔루션이 비용 효율적

5. 마이그레이션 전략:
```python
class AuthorizationService:
    def __init__(self, use_avp=False):
        self.auth_service = (AmazonVerifiedPermissions() if use_avp 
                           else OpenSourceAuthorizationService())
    
    async def check_permission(self, user, resource):
        return await self.auth_service.check_authorization(user, resource)
```

이러한 방식으로 AVP에서 오픈소스 솔루션으로의 점진적 마이그레이션이 가능합니다.