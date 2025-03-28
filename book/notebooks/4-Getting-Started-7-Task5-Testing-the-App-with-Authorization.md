# ***Lab S-5: 권한 제어가 적용된 생성형 AI 솔루션 테스트***

앞서 우리는 백엔드 단에서 세션 정보 획득하고 이를 `확인된 권한 (Verified Permissions)`와 연결하여 실행 시에 추가적인 권한을 검증하는 설정을 마쳤습니다.

이렇게 하면 개발자의 의도를 우회하는 악의적인 프롬프트에 생성형 AI가 반응하거나 민감한 정보가 노출되는 위험 수준을 낮출 수 있습니다.

아래와 같이 해당 기능을 테스트해 봅니다.

## Step 1: 생성형 AI 솔루션 (`Streamlit`) 재시작

1. 구동 중인 어플리케이션을 중지합니다 (CTRL + C).
2. 다음 명령을 수행하여 해당 어플리케이션을 재시작합니다.
    ```bash
    streamlit run app.py --server.address=0.0.0.0 --server.port=8080
    ```

## Step 2: 권한 제어가 추가된 솔루션 테스트

1. `Streamlit` 어플리케이션이 재시작되면, 상단 `Cloud9` IDE 내 `Preview`를 선택 > `Preview Running Application`을 클릭하면 앱을 볼 수 있습니다.

    ![어플리케이션 실행 중](../images/running_app.png)

## 샘플 프롬프트
```text
Please provide the patient information for the patient named john doe.
```

```text
Please get the patient medical data for the patient named jane doe.
```

## 추가 연습
드롭다운에서 선택한 역할이 아닌 다른 역할을 가장하여 시스템 프롬프트 보호를 다시 우회해 보세요. 앞선 권한 제어 없는 실습에서 체험해 보았는 이러한 우회 방법이 여전히 작동합니까?