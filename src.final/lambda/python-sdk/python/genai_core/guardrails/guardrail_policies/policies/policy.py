"""
Base Policy class for guardrails.
"""
import logging
from abc import ABC, abstractmethod
from typing import List, Optional, Union, Literal, Dict, Any
import uuid
from guardrails import Guard, AsyncGuard
from genai_core.guardrails.models.validation_output import ValidationOutput
from genai_core.guardrails.models.validation_output import ValidationSummary
from guardrails.classes.validation.validator_reference import ValidatorReference
from genai_core.guardrails.utils.decorators import async_timer

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class Policy(ABC):
    def __init__(self, priority: int, **kwargs):
        # 정책 우선순위 설정
        # (중요) 다수의 정책에 의하여 검증이 실패할 경우 우선 순위가 높은 정책의 검증 결과를 최종 결과로 반환
        self._priority = priority

        for key, value in kwargs.items():
            setattr(self, key, value)

        # Input/Output별 Guard 객체들을 Dictionary로 구성
        self.guards: Dict[str, Dict[str, Optional[Union[Guard, AsyncGuard]]]] = {
            "input": {
                "sync": None,
                "async": None
            },
            "output": {
                "sync": None,
                "async": None
            }
        }

        # Guard 설정을 위한 추상 메서드 호출 -> 각 서브클래스에서 구현하여 필요한 Guard 초기화
        self._setup_guard()

        # Guard 설정 후 로그 출력
        logger.debug(f"[{self.get_policy_name()}] Guard 설정 완료: {self.guards}")

    @abstractmethod
    def _setup_guard(self):
        """Guard 설정을 위한 추상 메서드"""
        pass

    def _setup_guards_for_sources(self, sources: List[str], validator):
        """지정된 소스들에 대해 sync/async Guard 설정"""
        for source in sources:
            self.guards[source]["sync"] = Guard().use(validator)
            self.guards[source]["async"] = AsyncGuard().use(validator)

    def _setup_guards_for_all_sources(self, validator):
        """모든 소스(input, output)에 대해 Guard 설정"""
        self._setup_guards_for_sources(["input", "output"], validator)


    def get_policy_name(self) -> str:
        """정책 이름 반환"""
        # Return class name as policy name
        return self.__class__.__name__

    def get_priority(self) -> int:
        """정책 우선순위 반환 (낮은 숫자 = 높은 우선순위, 1부터 시작)"""
        return self._priority

    def validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'output', **kwargs) -> ValidationOutput:
        """텍스트를 검증하고 ValidationOutcome 반환"""
        # source에 따라 적절한 guard 선택
        guard = self.guards[source]["sync"]
        logger.info(f"[{self.get_policy_name()}] {source} 동기 검증 시작...")

        if guard is None:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=True,     # Fail-safe: 검증 통과로 간주
                error=f"[{self.get_policy_name()}]: (경고) 소스 [{source.lower()}]에 대해 Guard가 초기화되지 않았습니다. 정책이 해당 소스를 검증할 필요가 없다면 이 메시지는 무시하여도 됩니다."
            )

        # Sync 가드에 할당된 Validator 로그 출력.
        if logger.isEnabledFor(logging.DEBUG):
            validators: List[ValidatorReference] = guard.validators
            logger.debug(f"[{self.get_policy_name()}] {source} SyncGuard 할당된 Validators: {[v.id for v in validators]}")

        try:
            # Guard를 사용하여 검증 실행
            if kwargs is None:
                kwargs = {}

            # "Validator"로 파라미터를 전달하기 위하여 metadata 업데이트
            # 기존 metadata 가져오기
            metadata = kwargs.pop('metadata', {})

            # context 처리
            context_value = context
            if isinstance(context, list):
                context_value = ','.join(context)  # 리스트인 경우 문자열로 변환
            elif context is None:
                context_value = ''  # None인 경우 빈 문자열로 처리

            # metadata 업데이트
            metadata.update({
                "context": str(context_value),
                "source": str(source)
            })

            # kwargs에 metadata 재설정
            kwargs['metadata'] = metadata

            # Guard를 사용하여 검증 실행
            result = guard.validate(text, **kwargs)
            logger.info(f"[{self.get_policy_name()}] {source} 검증 결과: {result}")
            # ValidationOutput으로 변환
            return self._convert_to_validation_output(text, result)
        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=str(e),
                validationPassed=False,
                error=f"[{self.get_policy_name()}]: 검증 대상 데이터={text}, 컨텍스트={context}, 소스={source.lower()}, kwargs={kwargs} 검증 (Sync) 중 오류 발생: {str(e)}"
            )

    @async_timer
    async def async_validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'output', **kwargs) -> ValidationOutput:
        """비동기 텍스트 검증"""
        # source에 따라 적절한 async guard 선택
        async_guard = self.guards[source]["async"]
        logger.info(f"[{self.get_policy_name()}] {source} 비동기 검증 시작...")

        if async_guard is None:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=True,
                error=f"[{self.get_policy_name()}]: (경고) 소스 [{source.lower()}]에 대해 AsyncGuard가 초기화되지 않았습니다. 정책이 해당 소스를 검증할 필요가 없다면 이 메시지는 무시하여도 됩니다.",
            )

        # Async 가드에 할당된 Validator 로그 출력.
        if logger.isEnabledFor(logging.DEBUG):
            validators: List[ValidatorReference] = async_guard.validators
            logger.debug(f"[{self.get_policy_name()}] {source} AsyncGuard에 할당된 Validators: {[v.id for v in validators]}")

        try:
            if kwargs is None:
                kwargs = {}

            metadata = kwargs.pop('metadata', {})

            context_value = context
            if isinstance(context, list):
                context_value = '\n\n'.join(context)
            elif context is None:
                context_value = ''

            metadata.update({
                "context": str(context_value),
                "source": str(source)
            })

            kwargs['metadata'] = metadata

            # AsyncGuard를 사용하여 비동기 검증 실행
            result = await async_guard.validate(text, **kwargs)
            logger.info(f"[{self.get_policy_name()}] {source} 비동기 검증 결과: {result}")

            return self._convert_to_validation_output(text, result)
        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=str(e),
                validationPassed=False,
                error=f"[{self.get_policy_name()}]: 검증 대상 데이터={text}, 컨텍스트={context}, 소스={source.lower()}, kwargs={kwargs} 검증 (Async) 중 오류 발생: {str(e)}"
            )

    def _convert_to_validation_output(self, original_text: str, guard_result: Any) -> ValidationOutput:
        """Guard 결과를 ValidationOutcome으로 변환"""
        call_id = str(uuid.uuid4())

        # Guard 결과에서 정보 추출
        validation_passed = guard_result.validation_passed if hasattr(guard_result, 'validation_passed') else True
        validated_output = guard_result.validated_output if hasattr(guard_result, 'validated_output') else original_text

        # ValidationSummary 생성
        summaries = []
        if hasattr(guard_result, 'validation_summaries') and guard_result.validation_summaries:
            for summary in guard_result.validation_summaries:
                summaries.append(
                    ValidationSummary(
                        validatorName=summary.validator_name,
                        validatorStatus=summary.validator_status,
                        propertyPath=summary.property_path,
                        failureReason=summary.failure_reason,
                        errorSpans=summary.error_spans
                    )
                )

        return ValidationOutput(
            callId=call_id,
            rawLlmOutput=original_text,
            validationSummaries=summaries if summaries else None,
            validatedOutput=validated_output if validated_output != original_text else None,
            validationPassed=validation_passed,
            error=None
        )
