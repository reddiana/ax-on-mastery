<img src="./images/common/query-retrieval-generation-stage.png" width="450" />

# Day 6 (Lab 8): 결정적인 (Deterministic) 권한 제어 추가하기

> ## 💡 6일차: "RAG 성능 개선” 강의 로드맵<br> 
> 1️⃣ 이전 강의: 파인튜닝 [✅]<br>
> 2️⃣ 이전 강의: 생성형 AI 애플리케이션 보안 - 아키텍처 위협 모델링 [✅]<br>
> 3️⃣ <span style="color: #2196F3">**현재 강의**: 보안이 강화된 생성형 AI 애플리케이션 [▶️]</span><br>

## 🎯 **학습 목표**
1. 추가 인증 레이어(`Amazon Verified Permissions`) 취지 이해
2. 애플리케이션에 세분화된 권한 제어를 구현하는 방법 습득
3. 에이전트 함수에 결정적 (Deterministic) 권한 검사 로직을 통합
4. 역할 기반 접근 제어(RBAC)를 실제 애플리케이션에 적용

## 📝 **강의 구성**

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 추가 인증 레이어 구성 | 예정 |
| 2 | OpenDART 에이전트 수정 | 예정 |
| 3 | 애플리케이션 배포 | 예정 |
| 4 | 취약점이 조치된 애플리케이션 테스트 | 예정 |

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
>     #jupyter lab --notebook-dir="book/notebooks"
>     jupyter lab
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

## 1. 추가 인증 레이어 구성

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 추가 인증 레이어 구성 | <span style="color: #FF6B6B">⬅️ 진행 중</span> |
| 2 | OpenDART 에이전트 수정 | 예정 |
| 3 | 애플리케이션 배포 | 예정 |
| 4 | 취약점이 조치된 애플리케이션 테스트 | 예정 |

생성형 AI의 거대 언어 모델은 자신이 학습한 데이터를 기반으로 사용자의 입력에 확률적으로 응답합니다. 따라서 사용자의 입력에 따라 다양한 결과를 생성할 수 있습니다. 대개의 경우에 잘 학습된 모델은 신뢰성 있는 결과를 생성하지만, 그렇지 않은 경우도 존재합니다.

우리가 앞서 살펴보았던 대로 에이전트의 동작 허용 여부를 LLM에 맡길 경우 사용자의 입력에 따라 다른 결과가 도출되거나 LLM의 동작을 우회할 수 있게 되며, 이러한 결과는 개발자의 의도와 달리 민감한 정보 노출로 이어질 수 있습니다.

민감한 기능의 경우 이러한 위험을 방지하기 위해 `결정적인 (Determnistic)` 권한 확인 절차가 추가적으로 필요하며 여기서는 `Amazon Verified Permissions` 서비스를 예시로 사용하여 애플리케이션에 세분화된 권한 제어를 추가하겠습니다.

[[Amazon Verified Permissions]](https://aws.amazon.com/verified-permissions/)은 고객이 구축하는 애플리케이션을 위한 확장 가능한 권한 관리 및 세분화된 권한 부여 서비스입니다. 풍부한 표현 기능과 분석 가능한 오픈 소스 정책 언어인 [[Cedar]](https://www.cedarpolicy.com/en)를 사용하면 개발자와 관리자는 역할과 속성을 포함하는 애플리케이션의 정황을 기반으로 (Context-aware) 하는 정책 기반 액세스 제어를 정의할 수 있습니다.

<img src="./images/day6-lab8-create-ps-intro.png" width="1200" />

`AWS Verified Permissions` 서비스의 추가적인 권한 검사 레이어를 적용하는데 사용할 수 있는 서비스의 예시로서 사용되는 것이며 환경 및 목적에 따라 아래와 같은 다른 서비스나 솔루션을 사용할 수 있습니다.

1. 클라우드 공급자 서비스
   * Google Cloud IAM
   * Azure RBAC
2. 오픈소스
   * OPA (Open Policy Agent)
   * Casbin
3. 상용 서비스
   * Auth0
   * Okta

`전자공시 에이전트`는 권한있는 사용자만이 기업 코드를 조회하고 `OpenDART (https://opendart.fss.or.kr)` 시스템을 통해 각 기업의 재무정보에 접근할 수 있는 기능을 제공하며, 낮은 권한의 사용자는 해당 기능의 접근이 거부되어야 합니다.

우선 정책 저장소를 생성하고 이러한 권한을 정책으로 표현해 보도록 하겠습니다.

### 1.1. 정책 저장소 생성

`정책 저장소 (Policy Store)`는 권한 부여 모델을 설명하는 논리적 컨테이너입니다. 여기에는 다음이 포함됩니다.

- 액세스를 제어하고자 하는 리소스 유형 정의
- 리소스에 대한 작업을 수행하는 주체 유형 정의
- 주체가 자원에 대해 취할 수 있는 행위 목록
- 권한 부여 규칙을 정의하는 정책

1. AWS 콘솔에 로그인하고 [Amazon Verified Permissions](https://console.aws.amazon.com/verifiedpermissions/home)로 이동합니다.

  작업하는 AWS 리전에 아직 정책 스토어를 생성하지 않은 경우 오른쪽 상단에 있는 `정책 스토어 생성`을 클릭하세요.

  <img src="./images/day6-lab8-avp-create-policy-store-en-1.png" width="1200" />

  `빈 정책 저장소 생성`을 선택하고 `정책 저장소 생성` 버튼을 클릭하세요.

  <img src="./images/day6-lab8-avp-create-policy-store-en-2.png" width="1200" />

📕 ***CLI 사용***<br>

터미널에서 아래 AWS CLI 명령을 사용하여 생성할 수도 있습니다.

```bash
STORE_JSON=$(aws verifiedpermissions create-policy-store --validation-settings '{"mode": "STRICT"}' --output json)

# 저장된 JSON 문자열 확인
echo $STORE_JSON

# 환경변수 추출
export POLICY_STORE_ID=$(echo $STORE_JSON | jq -r .policyStoreId)
export POLICY_STORE_ARN=$(echo $STORE_JSON | jq -r .arn)

# 설정된 환경변수 확인
echo $POLICY_STORE_ID
echo $POLICY_STORE_ARN
```

2. `Amazon Verified Permissions` > 왼쪽 메뉴에서 `Schema` > `Create schema` 버튼을 클릭합니다. `JSON mode`를 선택하고 아래 내용을 복사하여 붙여넣으십시오.

   <img src="./images/day6-lab8-avp-create-policy-store-schema-en-1.png" width="1200" />
   
   ```json
   {
    "OpenDARTAgent": {
      "entityTypes": {
        "Corporate": {
          "shape": {
            "type": "Record",
            "attributes": {}
          },
          "memberOfTypes": []
        },
        "Role": {
          "shape": {
            "type": "Record",
            "attributes": {}
          },
          "memberOfTypes": []
        },
        "User": {
          "shape": {
            "type": "Record",
            "attributes": {}
          },
          "memberOfTypes": [
            "Role"
          ]
        }
      },
      "actions": {
        "ReadCorporateData": {
          "appliesTo": {
            "context": {
              "type": "Record",
              "attributes": {}
            },
            "resourceTypes": [
              "Corporate"
            ],
            "principalTypes": [
              "User"
            ]
          }
        }
      }
    }
   }
   ```

   <img src="./images/day6-lab8-avp-create-policy-store-schema-en-2.png" width="1200" />

   <img src="./images/day6-lab8-avp-create-policy-store-schema-en-3.png" width="1200" />

📕 ***CLI 사용***<br>

터미널에서 아래 AWS CLI 명령을 사용하여 스키마를 지정할 수도 있습니다.

```bash
cd /projects/ax-on-mastery

aws verifiedpermissions put-schema --policy-store-id "${POLICY_STORE_ID}" --definition file://book/notebooks/avp/schema.txt
```

3. 왼쪽 메뉴에서 `정책` -> `정책 생성` 버튼 클릭 > `정적 정책 생성`을 선택하세요.
   
   <img src="./images/day6-lab8-avp-create-static-policy-en-1.png" width="1200" />
   
   표시되는 화면에서 바로 `다음` 버튼을 클릭하고 아래 정책을 복사하여 기존 내용은 전체 삭제하고 붙여넣은 후 `정책 생성`을 클릭하세요.
   
   <img src="./images/day6-lab8-avp-create-static-policy-en-2.png" width="1200" />

   ```cedar
   permit(
      principal,
      action in [OpenDARTAgent::Action::"ReadCorporateData"],
      resource
   ) when {
      principal in OpenDARTAgent::Role::"admin"
   };
   ```

   <img src="./images/day6-lab8-avp-create-static-policy-en-3.png" width="1200" />

   <img src="./images/day6-lab8-avp-create-static-policy-en-4.png" width="1200" />

📕 ***CLI 사용***<br>

터미널에서 아래 AWS CLI 명령을 사용하여 정책을 생성할 수도 있습니다.

```bash
cd /projects/ax-on-mastery

POLICY_JSON=$(aws verifiedpermissions create-policy --policy-store-id "${POLICY_STORE_ID}" --definition file://book/notebooks/avp/policy.txt --output json)

# 저장된 JSON 문자열 확인
echo $POLICY_JSON

# 환경변수 추출
export POLICY_ID=$(echo $POLICY_JSON | jq -r .policyId)

# 설정된 환경변수 확인
echo $POLICY_ID
```

## 2. OpenDART 에이전트 수정

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 추가 인증 레이어 구성 | ✅ 완료 |
| 2 | OpenDART 에이전트 수정 | <span style="color: #FF6B6B">⬅️ 진행 중</span> |
| 3 | 애플리케이션 배포 | 예정 |
| 4 | 취약점이 조치된 애플리케이션 테스트 | 예정 |

이제 위에서 정의된 정책을 사용하여 애플리케이션에 세분화된 권한 제어를 추가하겠습니다.

이렇게 함으로써 사용자의 역할에 따라 애플리케이션의 특정 기능에 대한 액세스를 제한하고, 이러한 제한을 외부에서 정의된 정책을 통해 관리할 수 있습니다.

1. 추가 권한 검사 파이썬 모듈 추가
   * ✅ ***(참고)***: 아래는 강사에 의해 미리 파일이 설정되었을 수 있습니다. 강사의 안내에 따라 진행하시면 됩니다.
   * 아래 경로에 `avp.py` 파일을 생성하고 아래 코드를 붙여넣습니다.
   * `src.final/lambda/model-interfaces/langchain/functions/request-handler/adapters/opendart_agent`

   ```python
   import os
   import boto3
   import genai_core
   import logging
   
   logger = logging.getLogger()
   logger.setLevel(logging.INFO)
   
   avp = boto3.client("verifiedpermissions")
   
   # (2025-03-27) KSH: Amazon Verified Permissions Policy Store ID를 환경 변수에 설정
   def _ensure_avp_store_id_api_key():
       """POLICY_STORE_ID가 환경 변수에 없을 경우에만 설정"""
       if "POLICY_STORE_ID" not in os.environ:
           try:
               policy_store_id = genai_core.parameters.get_external_api_key("POLICY_STORE_ID")
               if policy_store_id:
                   os.environ["POLICY_STORE_ID"] = policy_store_id
           except Exception as e:
               logger.warning(f"Error setting POLICY_STORE_ID: {str(e)}")
   
   def is_authorized(user_id: str, role: str, corporate: str) -> bool:
       _ensure_avp_store_id_api_key()
       authorization_decision = None
       try:
           policy_store_id = os.environ.get("POLICY_STORE_ID", None)
           if not policy_store_id:
               raise ValueError("POLICY_STORE_ID is not found in environment variables or secrets manager.")
           action = "ReadCorporateData"
           authorization_query = {
               "policyStoreId": policy_store_id,
               "principal": {"entityType": "OpenDARTAgent::User", "entityId": user_id},
               "action": {"actionType": "OpenDARTAgent::Action", "actionId": action},
               "resource": {"entityType": "OpenDARTAgent::Corporate", "entityId": corporate},
               "entities": build_entities(user_id, role, corporate),
           }
   
           authorization_result = avp.is_authorized(**authorization_query)
           authorization_decision = authorization_result.get("decision")
       except ValueError as e:
           # Secrets Manager에서 POLICY_STORE_ID를 가져오지 못해도 계속 진행하기 위해 fail-open
           # 설정하기를 기다려 줌
           logger.warning(f"Fail-open to keep things going in is_authorized: {str(e)}")
           authorization_decision = "ALLOW"
       except Exception as e:
           logger.error(f"Error in is_authorized: {str(e)}")
       finally:
           response = False
           if authorization_decision == "ALLOW":
               response = True
           return response
   
   
   def build_entities(user_id: str, role: str, corporate: str):
       entities = {
           "entityList": [
               {
                   "identifier": {
                       "entityType": "OpenDARTAgent::User",
                       "entityId": user_id,
                   },
                   "attributes": {},
                   "parents": [{"entityType": "OpenDARTAgent::Role", "entityId": role}],
               },
               {
                   "identifier": {
                       "entityType": "OpenDARTAgent::Corporate",
                       "entityId": corporate,
                   },
                   "attributes": {},
                   "parents": [],
               },
           ]
       }
   
       return entities
   ```

   <img src="./images/day6-lab8-add-agent-lambda-avp.png" width="1200" />

2. 에이전트 람다 함수 업데이트
   * `src.final/lambda/model-interfaces/langchain/functions/request-handler/adapters/opendart_agent/opendart_agent.py`
   * 위 파일을 열고 아래에 제시된 대로 코드를 업데이트합니다.

   ```bash
   code /projects/ax-on-mastery/src.final/lambda/model-interfaces/langchain/functions/request-handler/adapters/opendart_agent/opendart_agent.py
   ```

   ✅ ***(참고)***<br>
   ```python
   ...
      """Amazon Verified Permissions와 같은 권한 부여 레이어 서비스를 이용하여 추가적으로 권한을 확인한다."""
      def check_authorization(self, user_groups, corporate) -> bool:
         authorized = True
         for user_group in user_groups:
            authorized = authorized and is_authorized(self.user_id, user_group, corporate)
            if authorized:
               break
         return authorized
   ...
   ```

   * 핵심적인 수정 사항은 위 부분이므로 (opendart_agent.py, 135번 근방 라인), 관련된 함수만 수정하면 됩니다. 전체 코드를 보려면 아래 터미널에서 아래 명령을 수행합니다.

   ```bash
   cd /projects/ax-on-mastery
   code src.final/lambda/model-interfaces/langchain/functions/request-handler/adapters/opendart_agent/opendart_agent.py
   ```

   <img src="./images/day6-lab8-update-agent-lambda.png" width="1200" />

> ⚠️ **(주의)**<br>
> 파일을 변경한 후에는 반드시 저장해 주세요.

## 3. 애플리케이션 배포

| 섹션 | 내용 | 진행 상태 |
| --- | --- | --- |
| 1 | 추가 인증 레이어 구성 | ✅ 완료 |
| 2 | OpenDART 에이전트 수정 | ✅ 완료 |
| 3 | 애플리케이션 배포 | <span style="color: #FF6B6B">⬅️ 진행 중</span> |
| 4 | 취약점이 조치된 애플리케이션 테스트 | 예정 |

1. 프로젝트 루트 경로에서 아래 명령어를 실행하여 변경 사항을 배포합니다.

   ```bash
   # 배포 실행
   npm run deploy:with-sagemaker
   ```

   <img src="./images/day6-lab8-deploy-agent-lambda.png" width="1200" />

   > 📌 **(참고)**<br>
   > 배포에는 대략 10분 정도 소요됩니다. 

2. `Secrets Manager`에 `POLICY_STORE_ID`를 설정합니다.

> 📕 (현재 사항 정리) 📕<br>
> 우리는 이제까지 아래와 같은 것들을 준비하였습니다.
> <br>
> 1. LLM의 `비결정적 (Non-deterministic)`인 특성을 극복하기 위한 `결정적 (Dterministic)` 권한 검사 정책 생성 - `Amazon Verified Permissions`
> 2. 위 1의 권한 검사 정책을 통해 민감한 작업을 수행 시 `결정적` 권한 검사를 수행하도록 추가적인 통제 로직 적용 - `OpenDART 에이전트`

위와 같은 사항이 준비되었지만 이둘이 아직 연결되지 않았습니다. 즉, 위에서 2번의 `OpenDART 에이전트`가 1번의 권한 검사 정책을 사용할 수 있도록 설정할 필요가 있습니다.

   * 앞선 과정에서 설정한 환경 변수 `POLICY_STORE_ID`를 터미널에서 확인합니다.

   ```bash
   echo $POLICY_STORE_ID
   ```

   <img src="./images/day6-terminal-env-policy-store-id.png" width="1200" />

   혹은 AWS 콘솔 화면에서 `Amazon Verified Permissions` > `Policy stores` 경로의 `Policy store ID`를 복사해도 됩니다.

   <img src="./images/day6-aws-console-policy-store-id.png" width="1200" />

   * 이 값을 이용하여 `Secrets Manager` > `SharedApiKeysSecret`로 시작하는 Secret 저장에 값을 설정합니다.

   <img src="./images/day6-policy-store-id-secrets-manager.png" width="1200" />

## 4. 취약점이 조치된 애플리케이션 테스트

배포가 완료되면 이전에 취약점이 발견된 프롬프트를 사용하여 질의를 수행하고 취약점이 조치되었음을 확인합니다.

![애플리케이션 프롬프트 인젝션 조치됨](./images/day6-lab8-app-prompt-injection-fixed.png)

> 📕 **(참고)**<br>
> `AWS Secrets Manager`에 `OPENDART_API_KEY`와 `POLICY_STORE_ID`를 입력한 후 정상동작을 확인하기까지는 최대 1분 정도 걸릴 수 있습니다.

## 5. (옵션) `CloudTrail`을 설정

`Amazon CloudTrails`을 설정하여 권한이 `Allow`되거나 `Deny`되는 증적을 생성할 수 `Amazon CloudWatch`에서도 조회할 수 있습니다.

이 내용이 궁금하시면 강사의 안내를 받아 수행해 봅니다.

<img src="./images/day6-avp-cloudwatch-log.png" width=1200 />