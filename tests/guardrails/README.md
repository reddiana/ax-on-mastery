# Guardrails 테스트 가이드 (WIP)

이 디렉토리는 Guardrails Lambda 함수와 HallucinationPolicy에 대한 테스트 코드를 포함합니다.

## 테스트 파일 구조

```
tests/guardrails/
├── README.md                    # 이 파일
├── test_lambda_handler.py       # Lambda handler 기본 테스트
├── test_hallucination_policy.py # HallucinationPolicy 전용 테스트
└── test_integration.py          # 통합 테스트
```

## 테스트 파일 설명

### 1. test_lambda_handler.py
- Lambda handler의 기본 동작 테스트
- 가드레일 초기화 테스트
- 다양한 정책들의 기본 검증 테스트
- payload를 통한 guardrail async_validate 호출 테스트

### 2. test_hallucination_policy.py
- HallucinationPolicy 전용 테스트
- async_validate 메서드의 다양한 시나리오 테스트
- 할루시네이션 감지 케이스들 테스트
- 컨텍스트 처리 (문자열, 리스트, None) 테스트

### 3. test_integration.py
- Lambda handler와 HallucinationPolicy의 통합 테스트
- End-to-End 워크플로우 테스트
- 동시 검증 테스트
- 오류 처리 테스트

## 테스트 실행 방법

### 편의 스크립트 사용
```bash
# 모든 테스트
python tests/guardrails/run_tests.py --test-type all --verbose

# HallucinationPolicy만
python tests/guardrails/run_tests.py --test-type hallucination

# 비동기 테스트만
python tests/guardrails/run_tests.py --async-only
```

### 전체 guardrails 테스트 실행
```bash
cd /path/to/project
python -m pytest tests/guardrails/ -v
```

### 특정 테스트 파일 실행
```bash
# Lambda handler 테스트
python -m pytest tests/guardrails/test_lambda_handler.py -v

# HallucinationPolicy 테스트
python -m pytest tests/guardrails/test_hallucination_policy.py -v

# 통합 테스트
python -m pytest tests/guardrails/test_integration.py -v
```

### 특정 테스트 메서드 실행
```bash
# HallucinationPolicy 초기화 테스트만 실행
python -m pytest tests/guardrails/test_hallucination_policy.py::TestHallucinationPolicy::test_hallucination_policy_initialization -v

# End-to-End 테스트만 실행
python -m pytest tests/guardrails/test_integration.py::TestGuardrailsIntegration::test_end_to_end_workflow -v
```

### 비동기 테스트만 실행
```bash
python -m pytest tests/guardrails/ -k "async" -v
```

### 개별 파일 직접 실행
```bash
# 각 테스트 파일은 직접 실행 가능
python tests/guardrails/test_lambda_handler.py
python tests/guardrails/test_hallucination_policy.py
python tests/guardrails/test_integration.py
```

## 테스트 데이터

### HallucinationPolicy 테스트 케이스

1. **명확한 할루시네이션**
   - LLM 응답: "삼성전자는 2023년에 매출이 500조원을 달성했습니다."
   - RAG 컨텍스트: "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다."
   - 예상 결과: 실패 (할루시네이션 감지)

2. **정확한 정보**
   - LLM 응답: "삼성전자의 2023년 매출은 258조 9,400억원입니다."
   - RAG 컨텍스트: "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다."
   - 예상 결과: 성공

3. **부분적 할루시네이션**
   - LLM 응답: "삼성전자의 2023년 매출은 258조원이며, 전년 대비 20% 증가했습니다."
   - RAG 컨텍스트: "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다."
   - 예상 결과: 실패 (증가/감소 정보 불일치)

## 주요 테스트 시나리오

### 1. Lambda Handler 테스트
- ✅ 기본 lambda_handler 호출
- ✅ 가드레일 초기화 확인
- ✅ payload를 통한 HallucinationPolicy 호출
- ✅ 여러 정책 동시 검증

### 2. HallucinationPolicy 테스트
- ✅ async_validate 메서드 호출
- ✅ 다양한 컨텍스트 형태 처리 (문자열, 리스트, None)
- ✅ 할루시네이션 감지 정확도
- ✅ ValidationOutput 구조 검증

### 3. 통합 테스트
- ✅ End-to-End 워크플로우
- ✅ 동시 검증 처리
- ✅ 오류 상황 처리
- ✅ 정책 로딩 확인

## 필수 환경 변수

테스트 실행 전 다음 환경 변수들이 설정되어야 합니다:

```bash
export AWS_REGION=ap-northeast-2
export AWS_DEFAULT_REGION=ap-northeast-2
# 기타 필요한 AWS 관련 환경 변수들
```

## 의존성

테스트 실행을 위해 다음 패키지들이 필요합니다:

- pytest
- pytest-asyncio
- aws-lambda-powertools
- boto3
- 기타 guardrails 관련 의존성들

## 주의사항

1. **실제 LLM 호출**: HallucinationPolicy 테스트는 실제 Amazon Bedrock LLM을 호출합니다.
2. **AWS 권한**: 테스트 실행 시 적절한 AWS 권한이 필요합니다.
3. **비동기 테스트**: 많은 테스트가 비동기로 실행되므로 pytest-asyncio가 필요합니다.
4. **테스트 시간**: LLM 호출로 인해 테스트 실행 시간이 길 수 있습니다.

## 트러블슈팅

### 일반적인 문제들

1. **모듈 import 오류**
   ```bash
   # sys.path 확인
   python -c "import sys; print('\n'.join(sys.path))"
   ```

2. **AWS 권한 오류**
   ```bash
   # AWS 자격 증명 확인
   aws sts get-caller-identity
   ```

3. **비동기 테스트 오류**
   ```bash
   # pytest-asyncio 설치
   pip install pytest-asyncio
   ```

## 테스트 결과 해석

- ✅ **PASSED**: 테스트 성공
- ❌ **FAILED**: 테스트 실패 (코드 수정 필요)
- ⚠️ **SKIPPED**: 테스트 건너뜀 (조건 불충족)
- 🔄 **XFAIL**: 예상된 실패 (알려진 이슈)