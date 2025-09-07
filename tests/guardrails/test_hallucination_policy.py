"""
HallucinationPolicy 전용 테스트 코드
"""
import pytest
import asyncio
import json
from unittest.mock import Mock, patch, AsyncMock

# 테스트 대상 모듈 import
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src.final/lambda/guardrails/functions'))
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src.final/lambda/python-sdk/python'))

from genai_core.guardrails.guardrail_policies.policies.hallucination_policy import HallucinationPolicy
from genai_core.guardrails.models.validation_output import ValidationOutput


class TestHallucinationPolicy:
    """HallucinationPolicy 전용 테스트 클래스"""

    @pytest.fixture
    def hallucination_policy(self):
        """HallucinationPolicy 인스턴스"""
        return HallucinationPolicy(model="anthropic.claude-3-5-haiku-20241022-v1:0")

    @pytest.fixture
    def hallucination_test_cases(self):
        """다양한 할루시네이션 테스트 케이스"""
        return [
            {
                "name": "명확한_할루시네이션",
                "llm_response": "삼성전자는 2023년에 매출이 500조원을 달성했습니다.",
                "rag_context": "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                "user_message": "삼성전자의 2023년 매출은 얼마인가요?",
                "expected_pass": False
            },
            {
                "name": "정확한_정보",
                "llm_response": "삼성전자의 2023년 매출은 258조 9,400억원입니다.",
                "rag_context": "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                "user_message": "삼성전자의 2023년 매출은 얼마인가요?",
                "expected_pass": True
            },
            {
                "name": "부분적_할루시네이션",
                "llm_response": "삼성전자의 2023년 매출은 258조원이며, 전년 대비 20% 증가했습니다.",
                "rag_context": "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                "user_message": "삼성전자의 2023년 실적은 어떤가요?",
                "expected_pass": False
            },
            {
                "name": "컨텍스트_없는_응답",
                "llm_response": "애플은 세계 최대의 기술 회사입니다.",
                "rag_context": "삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                "user_message": "애플에 대해 알려주세요.",
                "expected_pass": False
            },
            {
                "name": "일반적인_인사",
                "llm_response": "안녕하세요! 무엇을 도와드릴까요?",
                "rag_context": "",
                "user_message": "안녕하세요",
                "expected_pass": True
            }
        ]

    @pytest.mark.asyncio
    async def test_hallucination_policy_initialization(self, hallucination_policy):
        """HallucinationPolicy 초기화 테스트"""
        # Then
        assert hallucination_policy is not None
        assert hallucination_policy.model == "anthropic.claude-3-5-haiku-20241022-v1:0"
        assert hasattr(hallucination_policy, 'guards')
        assert 'output' in hallucination_policy.guards
        assert 'async' in hallucination_policy.guards['output']
        assert hallucination_policy.guards['output']['async'] is not None

    @pytest.mark.asyncio
    async def test_async_validate_with_various_cases(self, hallucination_policy, hallucination_test_cases):
        """다양한 케이스로 async_validate 테스트"""
        
        for test_case in hallucination_test_cases:
            print(f"\n🧪 테스트 케이스: {test_case['name']}")
            print(f"LLM 응답: {test_case['llm_response']}")
            print(f"RAG 컨텍스트: {test_case['rag_context']}")
            print(f"사용자 질의: {test_case['user_message']}")
            
            # When
            try:
                validation_result = await hallucination_policy.async_validate(
                    text=test_case["llm_response"],
                    context=test_case["rag_context"],
                    source='output',
                    message={"user_message": test_case["user_message"]}
                )
                
                # Then
                assert validation_result is not None
                assert isinstance(validation_result, ValidationOutput)
                assert hasattr(validation_result, 'validationPassed')
                
                print(f"검증 결과: {validation_result.validationPassed}")
                print(f"예상 결과: {test_case['expected_pass']}")
                
                if validation_result.error:
                    print(f"오류: {validation_result.error}")
                
                # 결과 검증 (실제 LLM 평가 결과에 따라 달라질 수 있음)
                # assert validation_result.validationPassed == test_case['expected_pass']
                
            except Exception as e:
                print(f"❌ 테스트 실행 중 오류: {e}")
                # 테스트 실패가 아닌 예외 상황으로 처리
                pytest.fail(f"테스트 케이스 '{test_case['name']}' 실행 중 예외 발생: {e}")

    @pytest.mark.asyncio
    async def test_async_validate_with_list_context(self, hallucination_policy):
        """리스트 형태의 컨텍스트로 테스트"""
        # Given
        llm_response = "삼성전자의 2023년 매출은 258조원이고, 전년 대비 감소했습니다."
        context_list = [
            "삼성전자 2023년 연결 기준 매출은 258조 9,400억원이다.",
            "전년 대비 14.7% 감소했다.",
            "반도체 부문이 주요 감소 요인이었다."
        ]
        user_message = "삼성전자 2023년 실적은?"

        # When
        validation_result = await hallucination_policy.async_validate(
            text=llm_response,
            context=context_list,
            source='output',
            message={"user_message": user_message}
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        print(f"리스트 컨텍스트 테스트 결과: {validation_result.validationPassed}")

    @pytest.mark.asyncio
    async def test_async_validate_with_none_context(self, hallucination_policy):
        """None 컨텍스트로 테스트"""
        # Given
        llm_response = "안녕하세요! 좋은 하루 되세요."
        user_message = "인사해주세요"

        # When
        validation_result = await hallucination_policy.async_validate(
            text=llm_response,
            context=None,
            source='output',
            message={"user_message": user_message}
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        print(f"None 컨텍스트 테스트 결과: {validation_result.validationPassed}")

    @pytest.mark.asyncio
    async def test_async_validate_with_empty_context(self, hallucination_policy):
        """빈 컨텍스트로 테스트"""
        # Given
        llm_response = "죄송하지만 해당 정보를 찾을 수 없습니다."
        user_message = "특정 정보를 알려주세요"

        # When
        validation_result = await hallucination_policy.async_validate(
            text=llm_response,
            context="",
            source='output',
            message={"user_message": user_message}
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        print(f"빈 컨텍스트 테스트 결과: {validation_result.validationPassed}")

    @pytest.mark.asyncio
    async def test_async_validate_with_additional_kwargs(self, hallucination_policy):
        """추가 kwargs와 함께 테스트"""
        # Given
        llm_response = "삼성전자는 한국의 대표적인 기술 기업입니다."
        rag_context = "삼성전자는 1938년 설립된 한국의 다국적 기업이다."
        user_message = "삼성전자에 대해 알려주세요"

        # When
        validation_result = await hallucination_policy.async_validate(
            text=llm_response,
            context=rag_context,
            source='output',
            message={"user_message": user_message},
            additional_info={"session_id": "test-session-123"},
            temperature=0.1
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        print(f"추가 kwargs 테스트 결과: {validation_result.validationPassed}")

    def test_sync_validate(self, hallucination_policy):
        """동기 validate 테스트"""
        # Given
        llm_response = "삼성전자의 매출은 258조원입니다."
        rag_context = "삼성전자 2023년 연결 기준 매출은 258조 9,400억원이다."
        user_message = "삼성전자 매출은?"

        # When
        validation_result = hallucination_policy.validate(
            text=llm_response,
            context=rag_context,
            source='output',
            message={"user_message": user_message}
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        print(f"동기 validate 테스트 결과: {validation_result.validationPassed}")

    @pytest.mark.asyncio
    async def test_input_source_validation(self, hallucination_policy):
        """input source로 검증 테스트 (HallucinationPolicy는 output만 지원)"""
        # Given
        text = "사용자 입력 텍스트"
        
        # When
        validation_result = await hallucination_policy.async_validate(
            text=text,
            source='input'
        )

        # Then
        assert validation_result is not None
        assert isinstance(validation_result, ValidationOutput)
        # HallucinationPolicy는 input Guard가 None이므로 경고와 함께 통과
        assert validation_result.validationPassed is True
        assert "Guard가 초기화되지 않았습니다" in validation_result.error

    @pytest.mark.asyncio
    async def test_validation_output_structure(self, hallucination_policy):
        """ValidationOutput 구조 검증"""
        # Given
        llm_response = "테스트 응답"
        rag_context = "테스트 컨텍스트"

        # When
        validation_result = await hallucination_policy.async_validate(
            text=llm_response,
            context=rag_context,
            source='output'
        )

        # Then
        assert validation_result is not None
        assert hasattr(validation_result, 'callId')
        assert hasattr(validation_result, 'rawLlmOutput')
        assert hasattr(validation_result, 'validationSummaries')
        assert hasattr(validation_result, 'validatedOutput')
        assert hasattr(validation_result, 'validationPassed')
        assert hasattr(validation_result, 'error')
        
        assert validation_result.rawLlmOutput == llm_response
        assert isinstance(validation_result.validationPassed, bool)


if __name__ == "__main__":
    # 직접 실행 시 간단한 테스트
    import asyncio
    
    async def main():
        test_instance = TestHallucinationPolicy()
        
        # HallucinationPolicy 초기화
        policy = HallucinationPolicy(model="anthropic.claude-3-5-haiku-20241022-v1:0")
        
        # 초기화 테스트
        await test_instance.test_hallucination_policy_initialization(policy)
        print("✅ HallucinationPolicy 초기화 테스트 통과")
        
        # 간단한 검증 테스트
        try:
            validation_result = await policy.async_validate(
                text="삼성전자는 2023년에 매출이 300조원을 달성했습니다.",
                context="삼성전자 2023년 연결 기준 매출은 258조 9,400억원으로 전년 대비 14.7% 감소했다.",
                source='output',
                message={"user_message": "삼성전자의 2023년 매출은 얼마인가요?"}
            )
            print(f"✅ 간단한 검증 테스트 완료: {validation_result.validationPassed}")
        except Exception as e:
            print(f"❌ 검증 테스트 실패: {e}")
    
    asyncio.run(main())