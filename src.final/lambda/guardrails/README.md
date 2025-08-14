# **Description**

[**inki-hong**](https://github.com/inki-hong)

https://github.com/shkim4u/ax-on-mastery/issues/4#issue-3308414325 - [inki-hong](https://github.com/inki-hong)

![Image](https://private-user-images.githubusercontent.com/13429184/476931504-6d0b1dd1-1596-406b-a0f5-9171d0cb2089.png?jwt=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJnaXRodWIuY29tIiwiYXVkIjoicmF3LmdpdGh1YnVzZXJjb250ZW50LmNvbSIsImtleSI6ImtleTUiLCJleHAiOjE3NTUxNTI5MDAsIm5iZiI6MTc1NTE1MjYwMCwicGF0aCI6Ii8xMzQyOTE4NC80NzY5MzE1MDQtNmQwYjFkZDEtMTU5Ni00MDZiLWEwZjUtOTE3MWQwY2IyMDg5LnBuZz9YLUFtei1BbGdvcml0aG09QVdTNC1ITUFDLVNIQTI1NiZYLUFtei1DcmVkZW50aWFsPUFLSUFWQ09EWUxTQTUzUFFLNFpBJTJGMjAyNTA4MTQlMkZ1cy1lYXN0LTElMkZzMyUyRmF3czRfcmVxdWVzdCZYLUFtei1EYXRlPTIwMjUwODE0VDA2MjMyMFomWC1BbXotRXhwaXJlcz0zMDAmWC1BbXotU2lnbmF0dXJlPTA1NTk2ODMzYjgyNTc4NzM2MmI3Y2VhMjA1MjgxZWU4YmUyNzA0ZmQzMWRhYjA0ZmFjMWU1ZDkzYjE3ZjZhMjYmWC1BbXotU2lnbmVkSGVhZGVycz1ob3N0In0.4NNVD7J6OEC1IFQL_tk98tLqo9Ws4PsMN3ikpsDOrQM)

## **커스텀 가드레일**

### **디자인 원칙**

- 커스텀 가드레일을 구현할 때, Bedrock Guardrails의 개념과 구조를 기준으로서 참고함
- Bedrock Guardrails와 커스텀 가드레일 구현체도 함께 사용할 수 있는 유연한 구조를 지향함 (이를 위해서 필요시 Adapter Pattern 등을 사용)

### **개념**

- **Guardrail** (가드레일)
    - 프롬프트 및 LLM 답변을 보호하는 장치
    - 여러 개의 Guardrail Policy를 포함할 수 있음
    - Guardrail을 실행하는 메소드가 존재하며, 이를 실행하면 포함하고 있는 모든 Guardrail Policy를 실행함
    - 2가지 모드를 제공함
        - **Short-Circuit Evaluation** - Guardrail Policy 중 Deny가 나오면 바로 끝남 (Guardrail 전체가 Deny가 됨)
        - **Full Evaluation** - 개별 Guardrail Policy Allow / Deny 여부에 상관 없이 끝까지 진행함 (Guardrail 전체가 Allow인지 Deny인지는 클라이언트가 내용 보고 결정)
    - **(EDITED)** 성능 및 자원효율성 측면에서, Guardrail Policy들을 개별적으로 실행하는 것이 아니라 "모아서 한 번에" 실행하는 것이 필요할 듯함 (이 경우에는 Short-Circuit Evaluation 필요 없음)
- **Guardrail Policy** (가드레일 정책)
    - 특정 관점에 대한 필터링을 수행하기 위한 개별 가드레일 요소
    - Guardrail Policy를 실행하는 메소드가 존재하며, 자체적인 로직에 따라 Allow 또는 Deny를 리턴함
    - **(EDITED)** 성능 및 자원효율성 측면에서, Guardrail Policy를 실행하지 않고 내용만 리턴하는 기능도 필요할 듯함
    - 참고로 Bedrock의 경우 6개의 가드레일 정책 타입이 존재함
        1. Content policy
        2. Topic policy
        3. Word policy
        4. Sensitive information policy
        5. Contextual grounding policy
        6. Automated reasoning policy
- 요구사항에 맞는 Guardrail Policy를 개발한 후 Guardrail에 추가하는 방식으로 자유롭게 구성 가능
- 코드 성격에 해당하는 Guardrail Policy는 청킹 전략과 유사하게 Strategy Pattern + Dynamic Loading을 적용
- 데이터 객체 성격에 해당하는 Guardrail은 단일 객체로 시작한 후 향후 로드맵 상에서 DynamoDB로 관리되는 객체로 확장

### **개발 필요한 Business Logic**

- 개별 Guardrail Policy 객체들 (현재 고객사 요구사항)
    1. 컨텐츠 필터
    2. 프롬프트 보호
    3. 토픽 관리
    4. 개인정보보호
    5. 환각 관리
- 단일 Guardrail 객체
- `ModelAdapter`에서 해당 단일 Guardrail을 사용함
- (향후 로드맵) Guardrail 객체를 여러 개 생성할 수 있으며, DynamoDB에서 관리됨
- (향후 로드맵) Application을 생성할 때 어느 Guardrail을 적용할 지를 선택할 수 있음
- Guardrail에 걸린 이력을 데이터로서 남김 (향후 통계로서 활용할 수 있도록)

### **Python Module Structure**

- `genai_core/guardrail_policies`에 개별 가드레일 정책들 추가 (`chunking_strategies`와 유사한 dynamic loading 구조)

### **APIs**

- **List Guardrail Policies**
- **Apply Guardrail Policy**
- (향후 로드맵) Guardrail CRUD

### **UI**

- List Guardrail Policies API 사용하여 가드레일 정책 정보를 확인할 수 있는 페이지

---

# **Activity**

### **inki-hong commented 3 days ago**

[**inki-hong**](https://github.com/inki-hong)

[3 days ago](https://github.com/shkim4u/ax-on-mastery/issues/4#issuecomment-3173385203)

**Author**

현재 고객사 프로젝트에서 필요로 하는 가드레일 정책 및 프로젝트 초기 제안 내용입니다.

1. **컨텐츠 필터**
   - IN / OUT
   - LLM 미사용
2. **프롬프트 보호**
   - IN
   - LLM 사용
   - https://hub.guardrailsai.com/validator/guardrails/detect_jailbreak
3. **토픽 관리**
   - IN
   - LLM 사용
   - https://hub.guardrailsai.com/validator/tryolabs/restricttotopic
4. **개인정보보호**
   - IN / OUT
   - LLM 미사용
   - https://hub.guardrailsai.com/validator/guardrails/detect_pii
5. **환각 관리**
   - OUT
   - LLM 사용
   - https://hub.guardrailsai.com/validator/arize-ai/llm_rag_evaluator

[inki-hong](https://avatars.githubusercontent.com/u/13429184?u=fc7f21f2d93dcfab2e203d212f5c1822a483effb&v=4&size=80)

### **inki-hong commented 3 days ago**

[**inki-hong**](https://github.com/inki-hong)

[3 days ago](https://github.com/shkim4u/ax-on-mastery/issues/4#issuecomment-3174209674)

**Author**

근데 생각해 보니...

챗봇과 한 마디 주고 받는데 LLM-based policy가 5개 붙어 있다고 해서 LLM call을 5번 하는 것은 너무 비효율적이겠네요.

개별 policy가 아닌 guardrail 레벨에서 "모아서 LLM에 한 번에 물어보는 것"이 필요할 것 같습니다... 🤔

[inki-hong](https://avatars.githubusercontent.com/u/13429184?u=fc7f21f2d93dcfab2e203d212f5c1822a483effb&v=4&size=80)

### **inki-hong commented 2 days ago**

[**inki-hong**](https://github.com/inki-hong)

[2 days ago](https://github.com/shkim4u/ax-on-mastery/issues/4#issuecomment-3178073676)

**Author**

**현재 고객사 요건**

1. 위에 언급된 5가지의 가드레일 / 정책
2. CAESAR 애플리케이션 별로 다른 가드레일을 적용할 수 있는 기능
    - 예 1 - 어떤 애플리케이션은 email을 개인정보로 보고 처리해야 하고 어떤 애플리케이션은 아닌 것으로 판단해야 함
    - 예 2 - 금지된 주제의 경우 애플리케이션 별로 금지된 주제가 다를 수 있음
3. CAESAR와 상관 없는 애플리케이션에서 CAESAR의 가드레일 기능을 사용할 수 있도록 API 제공
