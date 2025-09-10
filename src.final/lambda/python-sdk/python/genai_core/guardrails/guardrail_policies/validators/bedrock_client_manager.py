"""
Bedrock 클라이언트 싱글톤 매니저

모든 validator에서 공통으로 사용할 Bedrock 클라이언트를 싱글톤 패턴으로 관리합니다.
리소스 효율성을 위해 클라이언트 인스턴스를 재사용합니다.
"""
import logging
from typing import Dict, Optional
from threading import Lock
from genai_core.clients import get_bedrock_client
from langchain_aws import ChatBedrockConverse

logger = logging.getLogger(__name__)

class BedrockClientManager:
    """Bedrock 클라이언트를 싱글톤 패턴으로 관리하는 매니저"""
    
    _instance: Optional['BedrockClientManager'] = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if not getattr(self, '_initialized', False):
            self._bedrock_client = None
            self._chat_models: Dict[str, ChatBedrockConverse] = {}
            self._models_lock = Lock()
            self._initialized = True
            logger.info("BedrockClientManager 초기화 완료")
    
    def get_bedrock_client(self):
        """Bedrock 클라이언트 인스턴스를 반환 (싱글톤)"""
        if self._bedrock_client is None:
            with self._lock:
                if self._bedrock_client is None:
                    self._bedrock_client = get_bedrock_client()
                    logger.info("Bedrock 클라이언트 생성 완료")
        return self._bedrock_client
    
    def get_chat_model(self, model_name: str, temperature: float = 0.0, max_tokens: int = 4096) -> ChatBedrockConverse:
        """ChatBedrockConverse 모델 인스턴스를 반환 (모델별 캐싱)"""
        model_key = f"{model_name}_{temperature}_{max_tokens}"
        
        if model_key not in self._chat_models:
            with self._models_lock:
                if model_key not in self._chat_models:
                    bedrock_client = self.get_bedrock_client()
                    self._chat_models[model_key] = ChatBedrockConverse(
                        client=bedrock_client,
                        model=model_name,
                        temperature=temperature,
                        max_tokens=max_tokens,
                    )
                    logger.info(f"ChatBedrockConverse 모델 생성 완료: {model_key}")
        
        return self._chat_models[model_key]
    
    def clear_cache(self):
        """캐시된 모델들을 정리 (테스트나 메모리 정리 목적)"""
        with self._models_lock:
            self._chat_models.clear()
            logger.info("ChatBedrockConverse 모델 캐시 정리 완료")

# 편의를 위한 전역 함수들
def get_singleton_bedrock_client():
    """싱글톤 Bedrock 클라이언트를 반환"""
    return BedrockClientManager().get_bedrock_client()

def get_singleton_chat_model(model_name: str, temperature: float = 0.0, max_tokens: int = 4096) -> ChatBedrockConverse:
    """싱글톤 ChatBedrockConverse 모델을 반환"""
    return BedrockClientManager().get_chat_model(model_name, temperature, max_tokens)