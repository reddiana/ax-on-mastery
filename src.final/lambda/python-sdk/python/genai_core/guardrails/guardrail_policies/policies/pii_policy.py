"""
PII Policy implementation.
"""
import logging
from typing import List
from guardrails import Guard, AsyncGuard
from guardrails.types import OnFailAction

from .policy import Policy
from genai_core.guardrails.guardrail_policies.validators.pii import PII

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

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
        """
        PII 검출을 위한 Guard 설정
        📌 (참고) PII 검증은 Output에 대해서만 수행하므로 Output용 Guard만 설정
        """
        pii_validator = PII(
            entities=self.entities,
            model_name=None,
            on_fail=OnFailAction.FIX if self.mode == "mask" else OnFailAction.EXCEPTION,
            validate_checksum=self.validate_checksum
        )

        # # Output용 동기/비동기 Guard 설정
        # self.guards["output"]["sync"] = Guard().use(pii_validator)
        # self.guards["output"]["async"] = AsyncGuard().use(pii_validator)

        # Output에 대해서만 검증기 설정
        self._setup_guards_for_sources(["output"], pii_validator)

        logger.info(f"[{self.get_policy_name()}] Guard 설정 완료: entities={self.entities}")
