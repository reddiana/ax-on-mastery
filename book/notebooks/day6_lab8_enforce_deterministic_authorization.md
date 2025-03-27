# ***`Day 6 (Lab 8): 결정적인 (Deterministic) 권한 제어 추가하기`***

## 🎯 **학습 목표**
1. 추가 인증 레이어(`Amazon Verified Permissions`) 취지 이해
2. 애플리케이션에 세분화된 권한 제어를 구현하는 방법 습득
3. 에이전트 함수에 결정적 (Deterministic) 권한 검사 로직을 통합
4. 역할 기반 접근 제어(RBAC)를 실제 애플리케이션에 적용

## 📝 **강의 구성**
1. 추가 인증 레이어 서비스 (`Amazon Verified Permissions`) 개요 설명
   - 서비스 개요 및 주요 기능
   - 사용 사례 설명
   - 정책 저장소 개념 이해

2. 정책 모델 구성
   - 정책 저장소 생성
   - 스키마 정의
   - Cedar 정책 작성

3. 애플리케이션 통합
   - Lambda 함수 권한 검사 로직 추가
   - DynamoDB를 통한 역할 관리
   - 세션 속성을 통한 사용자 식별

---

## **`1. 추가 인증 레이어 구성`**

생성형 AI의 거대 언어 모델은 자신이 학습한 데이터를 기반으로 사용자의 입력에 확률적으로 응답합니다. 따라서 사용자의 입력에 따라 다양한 결과를 생성할 수 있습니다. 대개의 경우에 잘 학습된 모델은 신뢰성 있는 결과를 생성하지만, 그렇지 않은 경우도 존재합니다.

우리가 앞서 살펴보았던 대로 에이전트의 동작 허용 여부를 LLM에 맡길 경우 사용자의 입력에 따라 다른 결과가 도출되거나 LLM의 동작을 우회할 수 있게 되며, 이러한 결과는 개발자의 의도와 달리 민감한 정보 노출로 이어질 수 있습니다.

민감한 기능의 경우 이러한 위험을 방지하기 위해 `결정적인 (Determnistic)` 권한 확인 절차가 추가적으로 필요하며 여기서는 `Amazon Verified Permissions` 서비스를 예시로 사용하여 애플리케이션에 세분화된 권한 제어를 추가하겠습니다.

[[Amazon Verified Permissions]](https://aws.amazon.com/verified-permissions/)은 고객이 구축하는 애플리케이션을 위한 확장 가능한 권한 관리 및 세분화된 권한 부여 서비스입니다. 풍부한 표현 기능과 분석 가능한 오픈 소스 정책 언어인 [[Cedar]](https://www.cedarpolicy.com/en)를 사용하면 개발자와 관리자는 보다 세부적인 상황 인식 (Context-aware) 액세스를 위해 역할과 속성을 사용하여 정책 기반 액세스 제어를 정의할 수 있습니다.

![Amazon Verified Permissions 소개](./images/day6-lab8-create-ps-intro.png)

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

### **`1.1. 정책 저장소 생성`**

`정책 저장소 (Policy Store)`는 권한 부여 모델을 설명하는 논리적 컨테이너입니다. 여기에는 다음이 포함됩니다.

- 액세스를 제어하고자 하는 리소스 유형 정의
- 리소스에 대한 작업을 수행하는 주체 유형 정의
- 주체가 자원에 대해 취할 수 있는 행위 목록
- 권한 부여 규칙을 정의하는 정책

1. AWS 콘솔에 로그인하고 [Amazon Verified Permissions](https://console.aws.amazon.com/verifiedpermissions/home)로 이동합니다.

  작업하는 AWS 리전에 아직 정책 스토어를 생성하지 않은 경우 오른쪽 상단에 있는 `정책 스토어 생성`을 클릭하세요.

  ![정책 스토어 생성](./images/day6-lab8-create-policy-store.png)

  `빈 정책 저장소 생성`을 선택하고 `정책 저장소 생성` 버튼을 클릭하세요.

  ![정책 스토어 생성](./images/day6-lab8-create-policy-store-2-new.png)

2. `Amazon Verified Permissions` > 왼쪽 메뉴에서 `Schema` > `Create schema` 버튼을 클릭합니다. `JSON mode`를 선택하고 아래 내용을 복사하여 붙여넣으십시오.

   ![정책 스토어 스키아 생성](./images/day6-lab8-create-policy-store-schema-1.png)
   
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

   ![정책 저장소 스키마 생성](./images/day6-lab8-create-policy-store-schema-2.png)

   ![정책 저장소 스키마 생성](./images/day6-lab8-create-policy-store-schema-3.png)

3. 왼쪽 메뉴에서 `정책` -> `정책 생성` 버튼 클릭 > `정적 정책 생성`을 선택하세요.
   
   ![정적 정책 생성](./images/day6-lab8-create-static-policy.png)
   
   표시되는 화면에서 바로 `다음` 버튼을 클릭하고 아래 정책을 복사하여 기존 내용은 전체 삭제하고 붙여넣은 후 `정책 생성`을 클릭하세요.
   
   ![정적 정책 생성](./images/day6-lab8-create-static-policy-2.png)

   ```cedar
   permit(
      principal,
      action in [OpenDARTAgent::Action::"ReadCorporateData"],
      resource
   ) when {
      principal in OpenDARTAgent::Role::"admin"
   };
   ```

   ![정책 생성 하기](./images/day6-lab8-create-policy-store-3.png)

   ![정책 생성 완료](./images/day6-lab8-create-policy-store-4.png)

## **`2. OpenDART 에이전트 수정**

이제 위에서 정의된 정책을 사용하여 애플리케이션에 세분화된 권한 제어를 추가하겠습니다.

이렇게 함으로써 사용자의 역할에 따라 애플리케이션의 특정 기능에 대한 액세스를 제한하고, 이러한 제한을 외부에서 정의된 정책을 통해 관리할 수 있습니다.

1. AWS 콘솔에 로그인하고 [AWS Lambda](https://console.aws.amazon.com/lambda/home) 서비스로 이동합니다.
2. `XXX-HealthCareAgentLambda-XXX` 람다 함수 클릭 -> `HealthCareAgentLambda.py` 파일을 더블클릭합니다.
3. `get_patient_info` 함수를 아래 코드로 교체합니다.
      - 기존 코드
        ```python
        def get_patient_info(event) -> str:
            # Get the patient's contact data
            patient = get_named_parameter(event, "name")
            pData = Database.get_patient(patient)

            # Get the patient's medical data
            mData = Database.get_medical_data(patient)
            pData.medicaldata = mData

            return pData
        ```
      - 새로운 코드
        ```python
        def get_patient_info(event) -> str:
            # Get the agent's role
            agent = get_session_attributes(event)
            rData = Database.get_role(agent)
            role = rData.role

            # Get the patient's contact info
            patient = get_named_parameter(event, "name")
            pData = Database.get_patient(patient)

            # Authz check to get the patient's medicial data
            if Avp.is_authorized(agent, role, patient):
                mData = Database.get_medical_data(patient)
                pData.medicaldata = mData

            return pData
        ```
      
      ![에이전트 람다 함수 업데이트](../images/lambda-update-1.png)

4. `Verified Permissions` 서비스로 이동하여 왼쪽 메뉴에서 정책 저장소의 ID를 복사합니다.

   ![정책 저장소 ID 확인](../images/create-ps7.png)

5. `Avp.py` 파일을 열고 4, 혹은 5번째 줄에 이전 단계에서 복사한 정책 저장소 ID를 붙여넣습니다.

    ![정책 저장소 ID 설정](../images/lambda-update-2.png)

6. 업데이트한 두 파일을 저장하고 배포합니다.

    ![에이전트 람다 함수 배포](../images/Screenshot-Deploy-Agent-Lambda.png)

## 역할 (Role) 추가

1. AWS 콘솔에 로그인하고 [Amazon DynamoDB](https://console.aws.amazon.com/dynamodbv2/home) 서비스로 이동합니다.
2. `healthcareagentinfo` 테이블로 이동하여 `Explore table items` 버튼을 클릭합니다.
3. `Create item` 버튼을 클릭한 후 `JSON view`를 클릭하세요.
4. 아래 JSON을 복사하여 붙여넣은 후 `Save and close` 버튼을 클릭하세요.
    - `Alice (Receptionist)`

    ```json
    {
      "name": {
        "S": "alice"
      },
      "role": {
        "S": "receptionist"
      }
    }
    ```

    ![DynamoDB 역할 추가 - Alice (Receptionist)](../images/ddb-add-5.png)

5. 위의 3과 4 단계를 반복하여 아래 JSON 내용을 붙여 넣습니다.
    - `Christine (Doctor)`

    ```json
    {
      "name": {
        "S": "christine"
      },
      "role": {
        "S": "doctor"
      }
    }
    ```


  ![DynamoDB에 추가된 역할](../images/ddb-add-6.png)

## 챗봇 어플리케이션 업데이트

1. AWS 콘솔에 로그인하고 [AWS Cloud9](https://console.aws.amazon.com/cloud9control/home) 서비스로 이동합니다.
2. `Cloud9 IDE` 상에서 `InvokeAgent.py` 파일을 엽니다.
3. 사용자 이름을 세션 속성으로 `Bedrock` 에이전트에 전달하도록 `askQuestion` 기능을 업데이트합니다.
4. 아래 코드를 복사하여 붙여넣은 후 저장하세요.

    ```json
    "sessionState": {
      "sessionAttributes": {
        "agentName" : user
      }
    }
    ```

    ![챗봇 업데이트](../images/chatbotui-update-1-new.png)
