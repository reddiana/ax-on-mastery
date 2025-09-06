"""
Policy based guardrail strategy.

(2025-08-18) KSH: 이 가드레일 전략은 Ahead-of-time, Predefined, Built-in 가드레일 정책에 따라 가드레일을 구현한다.
- 가드레일 정책 구현 위치: ../guardrail_policies/guardrail_builtin_policies.py
"""
import asyncio
import logging
from typing import List, Union, Literal
import uuid
from .base import GuardrailStrategy
from genai_core.guardrails.guardrail_policies import Policy
from genai_core.guardrails.models.validation_output import ValidationOutput

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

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

    def _process_policy_result(self, policy_result, policy_index: int, all_summaries: List,
                              overall_passed: bool, validated_text: str, original_text: str, errors: List,
                              is_async: bool = True) -> tuple:
        """단일 정책 결과를 처리하고 통합 상태를 업데이트"""
        if isinstance(policy_result, Exception):
            if is_async:
                logger.warning(f"정책 {self.policies[policy_index].get_policy_name()} 실행 실패, 통과로 간주: {str(policy_result)}")
                return overall_passed, validated_text
            else:
                # 동기 버전에서는 예외를 실패로 처리
                overall_passed = False
                errors.append(f"가드레일 정책 검증 실패: {str(policy_result)}")
                return overall_passed, validated_text

        if not policy_result.validation_passed:
            overall_passed = False

        if policy_result.validation_summaries:
            all_summaries.extend(policy_result.validation_summaries)

        if policy_result.validated_output and validated_text == original_text:
            validated_text = policy_result.validated_output

        if policy_result.error:
            errors.append(policy_result.error)

        return overall_passed, validated_text

    def _create_validation_output(self, text: str, all_summaries: List, validated_text: str,
                                 overall_passed: bool, errors: List) -> ValidationOutput:
        """ValidationOutput 객체를 생성"""
        return ValidationOutput(
            callId=str(uuid.uuid4()),
            rawLlmOutput=text,
            validationSummaries=all_summaries if all_summaries else None,
            validatedOutput=validated_text if validated_text != text else None,
            validationPassed=overall_passed,
            error="; ".join(errors) if errors else None
        )

    def validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'output', **kwargs) -> ValidationOutput:
        """모든 정책을 실행하고 통합된 ValidationOutcome 반환"""
        all_summaries = []
        overall_passed = True
        validated_text = text
        errors = []

        for i, policy in enumerate(self.policies):
            try:
                policy_result = policy.validate(text, context=context, source=source, **kwargs)
                overall_passed, validated_text = self._process_policy_result(
                    policy_result, i, all_summaries, overall_passed, validated_text, text, errors, is_async=False
                )
            except Exception as e:
                overall_passed, validated_text = self._process_policy_result(
                    e, i, all_summaries, overall_passed, validated_text, text, errors, is_async=False
                )

        return self._create_validation_output(text, all_summaries, validated_text, overall_passed, errors)

    async def async_validate(self, text: str, *, context: Union[str, List[str]] = None, source: Literal['input', 'output'] = 'output', **kwargs) -> ValidationOutput:
        """모든 정책을 병렬로 실행하고 통합된 ValidationOutput 반환"""
        async_tasks = [
            policy.async_validate(text, context=context, source=source, **kwargs)
            for policy in self.policies
        ]

        try:
            policy_results = await asyncio.gather(*async_tasks, return_exceptions=True)

            all_summaries = []
            overall_passed = True
            validated_text = text
            errors = []

            for i, policy_result in enumerate(policy_results):
                overall_passed, validated_text = self._process_policy_result(
                    policy_result, i, all_summaries, overall_passed, validated_text, text, errors, is_async=True
                )

            return self._create_validation_output(text, all_summaries, validated_text, overall_passed, errors)

        except Exception as e:
            return ValidationOutput(
                callId=str(uuid.uuid4()),
                rawLlmOutput=text,
                validationSummaries=[],
                validatedOutput=text,
                validationPassed=False,
                error=f"비동기 검증 실행 중 오류 발생: {str(e)}"
            )
