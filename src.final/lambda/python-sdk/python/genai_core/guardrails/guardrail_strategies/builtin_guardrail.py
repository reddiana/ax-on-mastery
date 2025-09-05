"""
Policy based guardrail strategy.

(2025-08-18) KSH: 이 가드레일 전략은 Ahead-of-time, Predefined, Built-in 가드레일 정책에 따라 가드레일을 구현한다.
- 가드레일 정책 구현 위치: ../guardrail_policies/guardrail_builtin_policies.py
"""
import asyncio
from typing import List, Union, Literal
import uuid
from .base import GuardrailStrategy
from genai_core.guardrails.guardrail_policies.builtin_policies import Policy
from genai_core.guardrails.models.validation_output import ValidationOutput

class BuiltinGuardrailStrategy(GuardrailStrategy):
    """
    Implements a guardrail strategy that combines multiple builtin policies to validate input text.
    """
    def __init__(self, policies: List[Policy]):
        self.policies = policies

    @classmethod
    def get_strategy_name(cls) -> str:
        """Get the name of the strategy."""
        return "builtin"

    @classmethod
    def get_strategy_display_name(cls, locale: str = "ko") -> str:
        """Get the display name of the strategy based on locale."""
        return "빌트인 가드레일" if locale == "ko" else "Built-in Guardrail"

    @classmethod
    def get_strategy_description(cls, locale: str = "ko") -> str:
        """Get the description of the strategy based on locale."""
        return (
            "여러 빌트인 정책을 조합하여 입력 텍스트 혹은 응답을 검증합니다." if locale == "ko"
            else "Combines multiple built-in policies to validate input or response text."
        )

    @classmethod
    def get_priority(cls) -> int:
        """Get the display priority of the strategy (lower number = higher priority, 1-based)."""
        return 1

    def validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'input', **kwargs) -> ValidationOutput:
        """모든 정책을 실행하고 통합된 ValidationOutcome 반환"""
        all_summaries = []
        overall_passed = True
        validated_text = text
        errors = []

        for policy in self.policies:
            try:
                policy_result = policy.validate(text, context=context, source=source, **kwargs)

                if not policy_result.validation_passed:
                    overall_passed = False

                if policy_result.validation_summaries:
                    all_summaries.extend(policy_result.validation_summaries)

                if policy_result.validated_output and validated_text == text:
                    validated_text = policy_result.validated_output

                if policy_result.error:
                    errors.append(policy_result.error)

                if overall_passed is False:
                    # 하나라도 실패하면 중단
                    break
            except Exception as e:
                overall_passed = False
                errors.append(f"가드레일 정책 검증 실패: {str(e)}")

        uuid_str = str(uuid.uuid4())
        return ValidationOutput(
            callId=uuid_str,
            rawLlmOutput=text,
            validationSummaries=all_summaries if all_summaries else None,
            validatedOutput=validated_text if validated_text != text else None,
            validationPassed=overall_passed,
            error="; ".join(errors) if errors else None
        )

    async def async_validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'input', **kwargs) -> ValidationOutput:
        """모든 정책을 병렬로 실행하고 통합된 ValidationOutput 반환"""
        # 모든 정책을 병렬로 실행
        async_tasks = [
            policy.async_validate(text, context=context, source=source, **kwargs)
            for policy in self.policies
        ]

        try:
            # 병렬 실행
            policy_results = await asyncio.gather(*async_tasks, return_exceptions=True)

            # 결과 통합
            all_summaries = []
            overall_passed = True
            validated_text = text
            errors = []

            for i, policy_result in enumerate(policy_results):
                if isinstance(policy_result, Exception):
                    overall_passed = False
                    errors.append(f"정책 {self.policies[i].get_policy_name()} 실행 오류: {str(policy_result)}")
                    continue

                if not policy_result.validation_passed:
                    overall_passed = False

                if policy_result.validation_summaries:
                    all_summaries.extend(policy_result.validation_summaries)

                if policy_result.validated_output and validated_text == text:
                    validated_text = policy_result.validated_output

                if policy_result.error:
                    errors.append(policy_result.error)

            uuid_str = str(uuid.uuid4())
            return ValidationOutput(
                callId=uuid_str,
                rawLlmOutput=text,
                validationSummaries=all_summaries if all_summaries else None,
                validatedOutput=validated_text if validated_text != text else None,
                validationPassed=overall_passed,
                error="; ".join(errors) if errors else None
            )

        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=False,
                error=f"비동기 검증 실행 중 오류 발생: {str(e)}"
            )
