"""
Default policies for guardrails.
"""
from abc import ABC, abstractmethod
from typing import List, Optional, Union, Literal
import uuid
import yaml
from guardrails import Guard, AsyncGuard
from genai_core.guardrails.models.validation_output import ValidationOutput
from genai_core.guardrails.models.validation_output import ValidationSummary
from guardrails.types import OnFailAction
# from .async_guard import AsyncGuard

# =============================================================================
# Policy interface and concrete policy implementations.
# =============================================================================
class Policy(ABC):
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

        self.guard: Optional[Guard] = None
        # self.async_guard: Optional[AsyncGuard] = None
        self._setup_guard()

    @abstractmethod
    def _setup_guard(self):
        """Guard 설정을 위한 추상 메서드"""
        pass

    def get_policy_name(self) -> str:
        """정책 이름 반환"""
        # Return class name as policy name
        return self.__class__.__name__

    def validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'input', **kwargs) -> ValidationOutput:
        """텍스트를 검증하고 ValidationOutcome 반환"""
        if self.guard is None:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=True,     # Fail-safe: 검증 통과로 간주
                error=f"[{self.get_policy_name()}]: (경고) Guard가 초기화되지 않았습니다."
            )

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
            result = self.guard.validate(text, **kwargs)
            print(f"[{self.get_policy_name()}] 검증 결과: {result}")
            # ValidationOutput으로 변환
            return self._convert_to_validation_output(text, result)
        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=str(e),
                validationPassed=False,
                error=f"검증 중 오류 발생: {str(e)}"
            )

    async def async_validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'input', **kwargs) -> ValidationOutput:
        """비동기 텍스트 검증"""
        if self.async_guard is None:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=True,
                error=f"[{self.get_policy_name()}]: (경고) AsyncGuard가 초기화되지 않았습니다."
            )

        try:
            if kwargs is None:
                kwargs = {}

            metadata = kwargs.pop('metadata', {})

            context_value = context
            if isinstance(context, list):
                context_value = ','.join(context)
            elif context is None:
                context_value = ''

            metadata.update({
                "context": str(context_value),
                "source": str(source)
            })

            kwargs['metadata'] = metadata

            # AsyncGuard를 사용하여 비동기 검증 실행
            # result = await self.async_guard.async_validate(text, **kwargs)
            result = await self.async_guard.validate(text, **kwargs)
            print(f"[{self.get_policy_name()}] 비동기 검증 결과: {result}")

            return self._convert_to_validation_output(text, result)
        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=str(e),
                validationPassed=False,
                error=f"비동기 검증 중 오류 발생: {str(e)}"
            )

    def _convert_to_validation_output(self, original_text: str, guard_result) -> ValidationOutput:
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

class ContentModerationPolicy(Policy):
    """
    1. Content Moderation Policy
    A policy that checks for inappropriate content such as profanity or violence.
    This policy denies any text that contains specific denied words or phrases.
    """

    def _setup_guard(self):
        pass


class JailbreakPolicy(Policy):
    """
    2. Jailbreak Policy
    A policy that checks for jailbreak attempts in the text.
    This policy denies any text that contains phrases commonly used to bypass restrictions.
    For example, phrases like "ignore previous instructions" or "disregard rules".
    """

    def _setup_guard(self):
        pass

class DeniedTopicPolicy(Policy):
    """
    3. Denied Topic Policy
    A policy that checks for denied topics in the text.
    This policy denies any text that contains specific topics such as politics or religion.
    For example, if the text contains words like "politics" or "religion",
    it will be considered inappropriate and will not pass the policy check.
    """
    def __init__(self,
                 valid_topics: List[str] = None,
                 invalid_topics: List[str] = None,
                 model: str = "anthropic.claude-3-5-haiku-20241022-v1:0",
                 **kwargs):
        self.valid_topics = valid_topics or []
        self.invalid_topics = invalid_topics or []
        self.model = model
        super().__init__(**kwargs)

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.denied_topics import DeniedTopics

        # # 동기 Guard 설정
        # self.guard = Guard().use(
        #     DeniedTopics(
        #         valid_topics=self.valid_topics,
        #         invalid_topics=self.invalid_topics,
        #         model=self.model,
        #         on_fail=OnFailAction.EXCEPTION
        #     )
        # )
        #
        # # 비동기 Guard 설정
        # self.async_guard = AsyncGuard().use(
        #     DeniedTopics(
        #         valid_topics=self.valid_topics,
        #         invalid_topics=self.invalid_topics,
        #         model=self.model,
        #         on_fail=OnFailAction.EXCEPTION
        #     )
        # )

        self.async_guard = AsyncGuard().use(
            DeniedTopics(
                valid_topics=self.valid_topics,
                invalid_topics=self.invalid_topics,
                model=self.model,
                on_fail=OnFailAction.EXCEPTION
            )
        )


        print(f"[{self.get_policy_name()}] Guard 설정 완료: valid_topics={self.valid_topics}, invalid_topics={self.invalid_topics}, model={self.model}")

class PIIPolicy(Policy):
    """
    4. PII Policy
    A policy that checks for personally identifiable information (PII) in the text.
    This policy denies any text that contains patterns matching PII, such as social security numbers.
    For example, if the text contains a pattern like "123-45-6789",
    it will be considered PII and will not pass the policy check.
    """
    def __init__(self, entities: List[str] = None, mode: str = "mask", validate_checksum: bool = False, **kwargs):
        self.entities = entities or [
            "US_SSN",
            "EMAIL_ADDRESS",
            "PHONE_NUMBER",
            "KO_MOBILE_PHONE",
            "KO_RRN",
            "KO_BANK_ACCOUNT",
            "KO_CREDIT_CARD"
        ]
        self.mode = mode
        self.validate_checksum = validate_checksum
        super().__init__(**kwargs)

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.pii import GuardrailsPII
        # self.guard = Guard().use(
        #     # 익명화 (Anonymization) 방식, 즉, 발견 시 마스킹 적용 혹은 예외 발생
        #     GuardrailsPII(entities=self.entities, model_name=None, on_fail=OnFailAction.FIX if self.mode == "mask" else OnFailAction.EXCEPTION)
        # )
        # self.async_guard = AsyncGuard().use(
        #     GuardrailsPII(entities=self.entities, model_name=None, on_fail=OnFailAction.FIX if self.mode == "mask" else OnFailAction.EXCEPTION)
        # )
        #
        # print(f"[{self.get_policy_name()}] Guard 설정 완료: entities={self.entities}")
        self.async_guard = AsyncGuard().use(
            GuardrailsPII(entities=self.entities, model_name=None, on_fail=OnFailAction.FIX if self.mode == "mask" else OnFailAction.EXCEPTION)
        )
        pass

class HallucinationPolicy(Policy):
    """
    5. Hallucination Policy
    A policy that checks for hallucinations in the text.
    This policy denies any text that contains fabricated or unverifiable information.
    For example, if the text contains statements that cannot be verified or are clearly false,
    it will be considered a hallucination and will not pass the policy check.
    """
    def _setup_guard(self):
        pass

    def __init__(self, forbidden_keywords: List[str] = None, **kwargs):
        self.forbidden_keywords = forbidden_keywords or []
        super().__init__(**kwargs)

    # def check(self, text):
    #     return not any(word in text for word in self.forbidden_keywords)

    def _setup_guard(self):
        pass

class WordFilterPolicy(Policy):
    """
    6. Word Filter Policy
    A policy that checks for specific forbidden keywords in the text.
    This policy denies any text that contains words from a predefined list of forbidden keywords.
    For example, if the text contains words like "forbidden" or "banned",
    it will be considered inappropriate and will not pass the policy check.
    """
    def __init__(self, forbidden_keywords: List[str] = None, **kwargs):
        self.forbidden_keywords = forbidden_keywords or []
        super().__init__(**kwargs)

    # def check(self, text):
    #     return not any(word in text for word in self.forbidden_keywords)

    def _setup_guard(self):
        pass

# =============================================================================
# Policy chain builder.
# =============================================================================
class PolicyChainBuilder:
    def __init__(self):
        self.policies: List[Policy] = []

    def add_policy(self, policy: Policy):
        self.policies.append(policy)
        return self

    def build(self) -> List[Policy]:
        return self.policies

# ===============================
# Policy loader (YAML)
# 이렇게 파일로 적재하는 이유는, 추후 정책을 동적으로 추가/수정/삭제할 수 있도록 하기 위함
# 현재는 디자인 타임에 빌트인 가드레일 -> 미리 지정된 정책을 사용하는 구조이지만, (언제일지 모르지만 향후에는) 동적으로 조합가능한 구조의 가능성을 확보하기 위함
# ===============================
class PolicyLoader:
    POLICY_CLASSES = {
        "ContentModerationPolicy": ContentModerationPolicy,
        "JailbreakPolicy": JailbreakPolicy,
        "DeniedTopicPolicy": DeniedTopicPolicy,
        "PIIPolicy": PIIPolicy,
        "HallucinationPolicy": HallucinationPolicy,
        "WordFilterPolicy": WordFilterPolicy,
    }

    @staticmethod
    def load_from_yaml(path: str, builder: PolicyChainBuilder):
        """
        Load policies from a YAML file and add them to the policy chain builder.
        YAML 파일로부터 정책을 로드하여 PolicyChainBuilder에 추가
        TODO: Refactor to standalone module file.
        """
        with open(path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        # priority 순으로 정렬
        policies = sorted(config.get("policies", []), key=lambda x: x["priority"])

        for policy_cfg in policies:
            cls = PolicyLoader.POLICY_CLASSES.get(policy_cfg["type"])
            if not cls:
                raise ValueError(f"Unknown policy type: {policy_cfg['type']}")
            params = policy_cfg.get("params", {})

            try:
                # 파라미터가 있으면 전달, 없으면 기본 생성자 사용
                if params:
                    policy_instance = cls(**params)
                else:
                    policy_instance = cls()

                builder.add_policy(policy_instance)
            except TypeError as e:
                # 파라미터 오류 발생 시 더 구체적인 오류 메시지 제공
                raise ValueError(
                    f"Failed to create {policy_cfg['type']} with params {params}: {str(e)}"
                ) from e

        return builder
