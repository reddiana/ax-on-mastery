from presidio_analyzer import Pattern, PatternRecognizer

"""
한국 은행 계좌번호 인식기
개인정보에 관한 정규표현식 참고 사이트
- https://info-lab.tistory.com/292 
"""

class KoreaBankAccountRecognizer(PatternRecognizer):
    """한국 은행 계좌번호 인식기"""

    PATTERNS = [
        Pattern(
            "KO_BANK_ACCOUNT_PATTERN",
            r"([0-9,\-]{3,6}\-[0-9,\-]{2,6}\-[0-9,\-])",
            0.6
        ),
    ]

    CONTEXT = ["계좌번호", "계좌", "은행", "예금", "적금", "account"]

    def __init__(self, supported_language="ko", validate_checksum: bool = False):
        super().__init__(
            supported_entity="KO_BANK_ACCOUNT",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
            supported_language=supported_language
        )
        self.validate_checksum = validate_checksum
