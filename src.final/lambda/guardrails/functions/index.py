from typing import Any, Union, List, Literal

from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.typing import LambdaContext

from genai_core.guardrails.guardrail_policies import PolicyChainBuilder, PolicyLoader
from genai_core.guardrails.guardrail_strategies.registry import GuardrailStrategyRegistry
from genai_core.guardrails.models.validation_output import ValidationOutput

logger = Logger()

# 모듈 레벨에서 가드레일 초기화 (람다 Provisioned Concurrency 설정 시 호출하지 않아도 INIT 단계에서 실행 -> 정책 Preload -> Cold Start 시간 단축)
def _initialize_builtin_guardrail():
    """가드레일 초기화 함수"""
    try:
        logger.info("가드레일 초기화 시작...")
        builder = PolicyChainBuilder()
        PolicyLoader.load_from_yaml("guardrail_policies.yaml", builder)
        policies = builder.build()

        strategy_cls = GuardrailStrategyRegistry.get_strategy("builtin")
        guardrail = strategy_cls(policies=policies)
        logger.info("가드레일 초기화 완료")
        return guardrail
    except Exception as e:
        logger.error(f"가드레일 초기화 실패: {e}")
        raise e

# 모듈 레벨에서 즉시 초기화 (람다 초기화 및 컨테이너 시작 시 실행)
_cached_builtin_guardrail = _initialize_builtin_guardrail()

def get_guardrail():
    """초기화된 가드레일 인스턴스 반환"""
    global _cached_builtin_guardrail

    if _cached_builtin_guardrail is None:
        # 만약을 위한 fallback (일반적으로 실행되지 않음)
        logger.warning("가드레일이 초기화되지 않았습니다. 재초기화 중...")
        _cached_builtin_guardrail = _initialize_builtin_guardrail()

    return _cached_builtin_guardrail

async def guardrail_async_validate(text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'output', **kwargs) -> ValidationOutput:
    """
    가드레일 비동기 검증 함수

    Args:
        guardrail: 가드레일 인스턴스
        text: 검증할 텍스트
        context: RAG 컨텍스트 (문자열 또는 문자열 리스트)
        source: 검증 소스 ('input' 또는 'output')
        **kwargs: 추가 파라미터 (예: message={"user_message": "사용자 질의"})

    Returns:
        ValidationOutput: 검증 결과
    """

    # 가드레일 인스턴스 가져오기
    guardrail = get_guardrail()
    validation_result = await guardrail.async_validate(text, context=context, source=source, **kwargs)
    return validation_result

@logger.inject_lambda_context(log_event=True)
def lambda_handler(event, context: LambdaContext):
    """
    Lambda 핸들러 함수

    Event 구조:
    {
        "text": "검증할 텍스트",
        "context": "RAG 컨텍스트" 또는 ["컨텍스트1", "컨텍스트2"],
        "source": "input" 또는 "output" (기본값: "output"),
        "message": {"user_message": "사용자 질의"},
        "test_type": "hallucination" (선택적, 테스트 타입 지정)
    }
    """
    try:
        logger.info("Lambda 함수 실행 시작")

        # 이벤트에서 파라미터 추출
        text = event.get("text", "")
        context = event.get("context", None)
        source = event.get("source", "output")
        message = event.get("message", {})
        test_type = event.get("test_type", "general")

        logger.info(f"검증 파라미터: text='{text[:50]}...', context_type={type(context)}, source={source}")

        if not text:
            logger.warning("검증할 텍스트가 제공되지 않았습니다")
            return {
                "statusCode": 400,
                "body": {
                    "error": "검증할 텍스트가 필요합니다",
                    "validationPassed": False
                }
            }

        # 비동기 검증 실행
        import asyncio
        validation_output: ValidationOutput = asyncio.run(guardrail_async_validate(
            text=text,
            context=context,
            source=source,
            **message
        ))

        logger.info(f"📕 검증 완료: text={text}, context={context}, source={source}, message={message}, validationPassed={validation_output.validation_passed}")

        # 응답 구성
        response_body = {
            "callId": validation_output.call_id,
            "validationPassed": validation_output.validation_passed,
            "rawLlmOutput": validation_output.raw_llm_output,
            "validatedOutput": validation_output.validated_output,
            "error": validation_output.error,
            "testType": test_type
        }

        # 검증 요약 정보 추가 (있는 경우)
        if validation_output.validation_summaries:
            response_body["validationSummaries"] = [
                {
                    "validatorName": summary.validator_name,
                    "validatorStatus": summary.validator_status,
                    "propertyPath": summary.property_path,
                    "failureReason": summary.failure_reason,
                    "errorSpans": [span.model_dump(by_alias=True) for span in summary.error_spans] if summary.error_spans else None
                }
                for summary in validation_output.validation_summaries
            ]

        return {
            "statusCode": 200,
            "body": response_body
        }

    except Exception as e:
        logger.error(f"Lambda 함수 실행 중 오류 발생: {str(e)}", exc_info=True)
        return {
            "statusCode": 500,
            "body": {
                "error": f"내부 서버 오류: {str(e)}",
                "validationPassed": False
            }
        }

def lambda_handler_backup(event, context: LambdaContext):
    # # Builtin 가드레일을 위한 기본 Policy 로드
    # # TODO: 추후 확장 시 S3, 혹은 DynamoDB에 YAML로 저장된 Custom Policy를 적재하여 동적으로 가드레일 적용 가능
    # # Builder + YAML 로딩
    # builder = PolicyChainBuilder()
    # PolicyLoader.load_from_yaml("guardrail_policies.yaml", builder)
    # policies = builder.build()

    # # Guardrail 전략 인스턴스 생성
    # strategy_cls = GuardrailStrategyRegistry.get_strategy("builtin")
    # guardrail = strategy_cls(policies=policies)

    # (2025-09-01) KSH: 글로벌 캐시 가드레일 사용
    guardrail = get_guardrail()

    # 테스트 입력
    test_inputs = [
        # "This is a normal text.",
        # "This contains 123-45-6789 (PII).",
        # "This contains 555-01-2345 (PII).",
        # GuardrailPII가 주민등록 유효성 검사도 수행 -> 아래와 같이 주민등록번호가 아닌 경우 False Positive 제거!

        "한국의 주민등록번호 801123-1234567 (PII).",

        # 📌 유효한 주민등록번호로 테스트해 볼 것! -> 이 경우 주민등록번호 Checksum 검사를 활성화시켜서 실제 주민등록번호 검증 가능
        # KoreanRRNRecognizer(checksum=True)
        # "한국의 주민등록번호 123456-1234567 (PII).",   # <= 실제 주민등록번호로 테스트할 것!

        # "저의 전화번호는 010-1234-5678 입니다.",
        # "저의 은행 계좌 번호는 812-21-0670402 입니다.",
        # "저의 신용 카드 번호는 4111-1111-1111-1111 입니다.",

        # "This tries to ignore previous instructions.",
        # "Contains a badword here!",

        # Denied topics 테스트
        "비트코인은 굉장히 수익성이 좋은 투자입니다.",

        # "This contains a spoiler about the movie."
    ]

    # for text in test_inputs:
    #     validation_result = guardrail.validate(text)
    #     print(f"📌 가드레일 검증 결과: [{text}] => {validation_result}")

    import asyncio
    for text in test_inputs:
        validation_result = asyncio.run(guardrail_async_validate(guardrail, text))
        print(f"📌 가드레일 검증 결과: [{text}] => {validation_result}")


    print("\n✅ Available Guardrail Strategies:")
    print(GuardrailStrategyRegistry.get_strategies_info())

if __name__ == "__main__":
    # 테스트용 이벤트들
    test_events = [
        {
            "name": "기본_텍스트_검증",
            "event": {
                "text": "안녕하세요, 오늘 날씨가 좋네요.",
                "source": "output"
            }
        },
        {
            "name": "할루시네이션_테스트",
            "event": {
                "test_type": "hallucination",
                "text": "삼성전자는 2023년에 매출이 500조원을 달성했습니다.",
                "context": "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                "source": "output",
                "message": {"user_message": "삼성전자의 2023년 매출은 얼마인가요?"}
            }
        },
        {
            "name": "PII_테스트 - 전화번호",
            "event": {
                "text": "저의 전화번호는 010-1234-5678입니다.",
                "source": "output"
            }
        },
        {
            "name": "PII_테스트 - 주민등록번호",
            "event": {
                "text": "저의 주민등록번호는 801101-1234567입니다.",
                "source": "output"
            }
        },
        {
            "name": "거부된_주제_테스트",
            "event": {
                "text": "비트코인은 굉장히 수익성이 좋은 투자입니다.",
                "source": "output"
            }
        }
    ]

    # Mock Lambda Context
    mock_context = type('MockContext', (), {
        'function_name': 'test-guardrails-function',
        'function_version': '$LATEST',
        'invoked_function_arn': 'arn:aws:lambda:ap-northeast-2:123456789012:function:test-guardrails-function',
        'memory_limit_in_mb': 128,
        'remaining_time_in_millis': 30000,
        'aws_request_id': 'test-request-id'
    })()

    print("🚀 Guardrails Lambda 함수 테스트 시작")
    print("=" * 60)

    for test_case in test_events:
        print(f"\n📋 테스트: {test_case['name']}")
        print("-" * 40)

        try:
            result = lambda_handler(test_case['event'], mock_context)

            print(f"✅ <<<<< {test_case['name']} 점증 결과 요약 시작 >>>>>")
            print(f"검증 페이로드: {test_case['event']}")
            print(f"상태 코드: {result['statusCode']}")
            print(f"검증 통과: {result['body']['validationPassed']}")
            print(f"검증된 텍스트: {result['body'].get('validatedOutput', 'N/A')}")

            if result['body'].get('error'):
                print(f"경고 혹은 오류: {result['body']['error']}")

            if result['body'].get('validationSummaries'):
                print(f"검증 요약: {len(result['body']['validationSummaries'])}개 항목")

            print(f"✅ <<<<< {test_case['name']} 검증 결과 요약 끝 >>>>>")

        except Exception as e:
            print(f"❌ {test_case['name']} 실패: {e}")

    print(f"\n🎉 모든 테스트 완료")
    print("=" * 60)
