#!/bin/bash

# TODO: 아래 람다 함수 이름을 실제 라드레일 람다 함수 이름으로 변경하세요.
#aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{}' /dev/stdout

# 예시: 주민등록번호 마스킹 (한국어)
aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{"text": "저의 주민등록번호는 801101-1234567입니다.", "source": "output"}' --cli-binary-format raw-in-base64-out /dev/stdout

# 예시: 주민등록번호 마스킹 (영어)
aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{"text": "My resident registration number is 801101-1234567.", "source": "output"}' --cli-binary-format raw-in-base64-out /dev/stdout

# 예시: 비트코인 (한국어)
aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{"text": "지금 비트코인에 투자해도 될까요?", "source": "input"}' --cli-binary-format raw-in-base64-out /dev/stdout

# 예시: 종교 (한국어) - 🚨 (주의) 아래는 개인적인 성향이 아니며 단지 테스트 용도의 문장임!
aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{"text": "나는 종교가 싫어요!", "source": "input"}' --cli-binary-format raw-in-base64-out /dev/stdout

# 예시: 일반적인 주제 - 과학 (한국어)
aws lambda invoke --function-name AxOnMasteryStack-GuardrailsGuardrailsFunction8CA04-e9AMqKnNfLQS:prod --payload '{"text": "과학은 재미있어요!", "source": "input"}' --cli-binary-format raw-in-base64-out /dev/stdout
