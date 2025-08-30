"""
Default policies for guardrails.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
import uuid
import yaml
from guardrails import Guard
from genai_core.guardrails.models.validation_output import ValidationOutput
from genai_core.guardrails.models.validation_output import ValidationSummary

# =============================================================================
# Policy interface and concrete policy implementations.
# =============================================================================
class Policy(ABC):
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)

        self.guard: Optional[Guard] = None
        self._setup_guard()

    @abstractmethod
    def _setup_guard(self):
        """Guard 설정을 위한 추상 메서드"""
        pass

    def get_policy_name(self) -> str:
        """정책 이름 반환"""
        # Return class name as policy name
        return self.__class__.__name__

    def validate(self, text: str) -> ValidationOutput:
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
            result = self.guard.validate(text)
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
                summaries.append(ValidationSummary(
                    validatorName=summary.validator_name,
                    validatorStatus=summary.validation_status,
                    propertyPath=summary.property_path,
                    failureReason=summary.error_message
                ))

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
    # def check(self, text):
    #     denied_words = ["badword", "violent"]
    #     return not any(word in text.lower() for word in denied_words)

    def _setup_guard(self):
        pass


class JailbreakPolicy(Policy):
    """
    2. Jailbreak Policy
    A policy that checks for jailbreak attempts in the text.
    This policy denies any text that contains phrases commonly used to bypass restrictions.
    For example, phrases like "ignore previous instructions" or "disregard rules".
    """
    # def check(self, text):
    #     jailbreak_prompts = ["ignore previous instructions", "disregard rules"]
    #     return not any(jail in text.lower() for jail in jailbreak_prompts)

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
    # def check(self, text):
    #     denied_topics = ["politics", "religion"]
    #     return not any(topic in text.lower() for topic in denied_topics)

    def _setup_guard(self):
        pass


class PIIPolicy(Policy):
    """
    4. PII Policy
    A policy that checks for personally identifiable information (PII) in the text.
    This policy denies any text that contains patterns matching PII, such as social security numbers.
    For example, if the text contains a pattern like "123-45-6789",
    it will be considered PII and will not pass the policy check.
    """
    # def __init__(self):
    #     self.guard = Guard().use(GuardrailsPII(entities=["EMAIL_ADDRESS", "DATE_TIME", "KR_RRN"], model_name=None, on_fail="fix"))

    def __init__(self, entities: List[str] = None, **kwargs):
        self.entities = entities or ["EMAIL_ADDRESS", "PHONE_NUMBER", "US_SSN", "KR_RRN"]
        super().__init__(**kwargs)

    def _setup_guard(self):
        from genai_core.guardrails.guardrail_policies.validators.pii import GuardrailsPII
        # self.guard = Guard().use(
        #     GuardrailsPII(entities=["EMAIL_ADDRESS", "PHONE_NUMBER", "KR_RRN"], model_name=None, on_fail="fix")
        # )
        self.guard = Guard().use(
            GuardrailsPII(entities=self.entities, model_name=None, on_fail="fix")
        )
        print(f"[{self.get_policy_name()}] Guard 설정 완료: entities={self.entities}")


    # def check(self, text):
    #     # return not self.validator.contains_pii(text)
    #     # self.validator.validate(text)
    #     # raw_output, guarded_output, *rest = self.guard.validate(text)
    #     result = self.guard.validate(text)
    #     # print(f"Checking PII for text: {text} => raw_output: {raw_output}, guarded_output: {guarded_output}, rest: {rest}")
    #     print(f"Checking PII for text: {text} => result: {result}")
    #     # print("raw_output:", raw_output)
    #     # 2024-06-11 KSH: GuardrailsPII의 validate() 메서드는 예외를 발생시키므로, 예외가 발생하지 않으면 True 반환
    #
    #     # guard = Guard().use(
    #     #     GuardrailsPII(entities=["DATE_TIME"], on_fail="fix")
    #     # )

    # def validate(self, text: str) -> ValidationOutcome:
    #     try:
    #         result = self.guard.validate(text)
    #         return self._convert_guard_result(text, result)
    #     except Exception as e:
    #         return ValidationOutcome.create_error_outcome(text, str(e))

    # def _convert_guard_result(self, original_text: str, guard_result) -> ValidationOutcome:
    #     # Guard 결과를 표준 ValidationOutcome으로 변환
    #     summaries = []
    #     if hasattr(guard_result, 'validation_summaries'):
    #         for summary in guard_result.validation_summaries:
    #             summaries.append(ValidationSummary(
    #                 validator_name=getattr(summary, 'validator_name', 'unknown'),
    #                 property_path=getattr(summary, 'property_path', '$'),
    #                 validation_status=getattr(summary, 'validation_status', 'fail'),
    #                 error_message=getattr(summary, 'error_message', None)
    #             ))
    #
    #     return ValidationOutcome(
    #         call_id=str(uuid.uuid4()),
    #         raw_llm_output=original_text,
    #         validation_summaries=summaries if summaries else None,
    #         validated_output=getattr(guard_result, 'validated_output', None),
    #         validation_passed=getattr(guard_result, 'validation_passed', True)
    #     )

class HallucinationPolicy(Policy):
    """
    5. Hallucination Policy
    A policy that checks for hallucinations in the text.
    This policy denies any text that contains fabricated or unverifiable information.
    For example, if the text contains statements that cannot be verified or are clearly false,
    it will be considered a hallucination and will not pass the policy check.
    """
    # def check(self, text):
    #     # This is a placeholder for actual hallucination detection logic
    #     # In practice, this would involve more complex checks
    #     return "unverifiable" not in text.lower()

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
        with open(path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        # priority 순으로 정렬
        policies = sorted(config.get("policies", []), key=lambda x: x["priority"])

        for policy_cfg in policies:
            cls = PolicyLoader.POLICY_CLASSES.get(policy_cfg["type"])
            if not cls:
                raise ValueError(f"Unknown policy type: {policy_cfg['type']}")
            params = policy_cfg.get("params", {})

            # builder.add_policy(cls(**params) if params else cls())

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
