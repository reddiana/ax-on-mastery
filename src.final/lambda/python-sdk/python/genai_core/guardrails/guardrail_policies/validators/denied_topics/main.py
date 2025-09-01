import os
import json
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from guardrails.validator_base import (
	ErrorSpan,
    FailResult,
    PassResult,
    ValidationResult,
    Validator,
    register_validator,
)
from guardrails.stores.context import get_call_kwarg
from pydantic import BaseModel
from tenacity import retry, stop_after_attempt, wait_random_exponential

# genai_core 모듈 import
from genai_core.clients import get_bedrock_client
from langchain_aws import ChatBedrockConverse

# 입력으로부터 엔터티를 추출하기 위한 메타 클래스
class InferenceInput(BaseModel):
    text: str
    valid_topics: List[str]
    invalid_topics: List[str]

# 최종 추론 아웃풋
class InferenceOutput(BaseModel):
    found_topics: List[str]

@register_validator(name="guardrails/denied_topics", data_type="string")
class DeniedTopics(Validator):
    def __init__(
        self,
        valid_topics: Optional[List[str]] = None,
        invalid_topics: Optional[List[str]] = None,
        model: Optional[str] = "anthropic.claude-3-5-haiku-20241022-v1:0",
        on_fail: Optional[Callable[..., Any]] = None,
        use_local: bool = True,
        llm_threshold: Optional[int] = 3,
        **kwargs
    ):
        super().__init__(
            valid_topics=valid_topics,
            invalid_topics=invalid_topics,
            on_fail=on_fail,
            use_local=use_local,
            llm_threshold=llm_threshold,
            **kwargs
        )
        if valid_topics is None:
            self._valid_topics = []
        else:
            self._valid_topics = valid_topics
        if invalid_topics is None:
            self._invalid_topics = []
        else:
            self._invalid_topics = invalid_topics
        
        if not (self._valid_topics or self._invalid_topics):
            raise ValueError("Either valid topics or invalid topics must be specified.")
        
        self._model = model
        self._llm_threshold = llm_threshold
        if self._llm_threshold < 0 or self._llm_threshold > 5:
            raise ValueError("llm_threshold must be a number between 0 and 5 (inclusive).")
        
        if self.use_local:
            # Bedrock 클라이언트 및 모델 초기화
            self._bedrock_client = get_bedrock_client()
            self._chat_model = ChatBedrockConverse(
                client=self._bedrock_client,
                model=self._model,
                temperature=0.0,
                max_tokens=4096,
            )

    @retry(wait=wait_random_exponential(min=1, max=60), stop=stop_after_attempt(5), reraise=True)
    def _inference_local(self, model_input: InferenceInput) -> InferenceOutput:
        """
        Amazon Bedrock 모델을 사용한 토픽 분류
        """
        text = model_input.text
        valid_topics = model_input.valid_topics
        invalid_topics = model_input.invalid_topics
        candidate_topics = valid_topics + invalid_topics

        messages = [
            {
                "role": "system",
                "content": """You are a highly skilled topic identification expert with the following characteristics:
- You have extensive experience in content analysis and topic classification
- You are precise and methodical in identifying topics within text
- You maintain strict objectivity in your analysis
- You only identify topics that are explicitly or strongly implied in the text
- You provide results in clean, valid JSON format
- You never include topics that are only tangentially related"""
            },
            {
                "role": "user",
                "content": f"""
Given a text and a list of topics, return a valid json list of which topics are present in the text. If none, just return an empty list.

Output Format:
-------------
{{"topics_present": []}}

Text:
----
"{text}"

Topics: 
------
{candidate_topics}

Result:
------"""
            }
        ]

        try:
            # 모델 호출
            response = self._chat_model.invoke(messages)
            
            # 응답 내용 추출
            content = response.content
            
            # JSON 파싱 및 결과 반환
            result = json.loads(content)
            return InferenceOutput(found_topics=result.get("topics_present", []))
        except json.JSONDecodeError as e:
            print(f"❌ JSON 파싱 실패: {content}")
            raise e
        except Exception as e:
            print(f"❌ Bedrock API 호출 실패: {e}")
            raise e

    # TODO: 가다듬을 것
    def _validate(self, value: str, metadata: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """토픽 검증 메인 로직"""
        
        if not self.use_local:
            # 원격 추론 로직 (필요 시 구현)
            pass
        
        # 로컬 추론 수행
        if self._valid_topics:
            detected_topics = self._inference_local(value, self._valid_topics)
            if not detected_topics:
                return FailResult(
                    error_message=f"None of the valid topics {self._valid_topics} were detected in the text.",
                    fix_value=""
                )
        
        if self._invalid_topics:
            detected_topics = self._inference_local(value, self._invalid_topics)
            if detected_topics:
                return FailResult(
                    error_message=f"Detected invalid topics {detected_topics} in the text.",
                    fix_value=""
                )
        
        return PassResult()