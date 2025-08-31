import re
from typing import List, Optional
from presidio_analyzer import Pattern, PatternRecognizer
from presidio_analyzer import LocalRecognizer

class KoreanMobilePhoneRecognizer(LocalRecognizer):
    """한국 전화번호 인식기"""

    ENTITIES = ["KO_MOBILE_PHONE"]
    PATTERNS = [
        # 010-XXXX-XXXX 형태
        re.compile(r'\b010-\d{4}-\d{4}\b'),
        # 010XXXXXXXX 형태 (하이픈 없음)
        re.compile(r'\b010\d{8}\b'),
        # +82-10-XXXX-XXXX 형태
        re.compile(r'\+82-10-\d{4}-\d{4}\b'),
        # 82-10-XXXX-XXXX 형태
        re.compile(r'\b82-10-\d{4}-\d{4}\b'),
        # +8210XXXXXXXX 형태 (하이픈 없음)
        re.compile(r'\+8210\d{8}\b'),
        # 8210XXXXXXXX 형태 (하이픈 없음)
        re.compile(r'\b8210\d{8}\b'),
    ]
    CONTEXT = ["전화", "번호", "핸드폰", "휴대폰", "연락처", "phone", "mobile", "cell", "telephone"]

    def __init__(self, context: Optional[List[str]] = None, supported_language: str = "ko"):
        super().__init__(
            supported_entities=self.ENTITIES,
            # (2025-08-31) KSH: Context를 사용하면 NLTK 모델을 적재하는 듯 -> NLTK 미사용 처리
            # context=context if context else self.CONTEXT,
            supported_language=supported_language
        )

    def analyze(self, text: str, entities: Optional[List[str]] = None, nlp_artifacts=None, **kwargs):
        """
        입력된 텍스트에서 한국 휴대폰 번호를 추출합니다.
        Presidio 스타일의 analyze 메서드 구현
        """
        from presidio_analyzer import RecognizerResult, AnalysisExplanation

        results = []
        for pattern in self.PATTERNS:
            for match in pattern.finditer(text):
                phone_number = match.group()
                if self.validate(phone_number):
                    # AnalysisExplanation 객체 생성
                    explanation = AnalysisExplanation(
                        recognizer=self.__class__.__name__,
                        original_score=0.9,
                        textual_explanation=f"Korean mobile phone number detected: {phone_number}"
                    )

                    result = RecognizerResult(
                        entity_type=self.ENTITIES[0],
                        start=match.start(),
                        end=match.end(),
                        score=0.9,
                        analysis_explanation=explanation,
                        recognition_metadata={
                            "pattern_name": "Korean Mobile Phone",
                            "validation_passed": True,
                            "phone_format": self._detect_phone_format(phone_number)
                        }
                    )
                    results.append(result)
        return results

    def _detect_phone_format(self, phone_number: str) -> str:
        """전화번호 형식을 감지하여 메타데이터에 추가"""
        if "+82" in phone_number:
            return "international_with_plus"
        elif phone_number.startswith("82"):
            return "international_without_plus"
        elif "-" in phone_number:
            return "domestic_with_hyphen"
        else:
            return "domestic_without_hyphen"

    def validate(self, phone_number: str) -> bool:
        """
        추출된 번호가 유효한지 검증합니다.
        """
        # 숫자만 추출
        clean_number = re.sub(r'[^\d]', '', phone_number)

        # 010으로 시작하는 11자리 번호 (국내 표준)
        if clean_number.startswith('010') and len(clean_number) == 11:
            return True

        # 국제번호 형태 처리
        # +82 10으로 시작하거나 82 10으로 시작하는 경우
        if clean_number.startswith('8210') and len(clean_number) == 12:
            return True

        return False

class KoreanRRNRecognizer(PatternRecognizer):
    """한국 주민등록번호 인식기"""

    PATTERNS = [
        Pattern(
            "KO_RRN_PATTERN",
            r"\b\d{6}[-\s]?[1-4]\d{6}\b",
            0.8
        ),
    ]

    CONTEXT = ["주민등록번호", "주민번호", "생년월일", "RRN"]

    def __init__(self, supported_language="ko", validate_checksum=False):
        patterns = self.PATTERNS
        self.validate_checksum = validate_checksum
        super().__init__(
            supported_entity="KO_RRN",
            patterns=patterns,
            # (2025-08-31) KSH: Context를 사용하면 NLTK 모델을 적재하는 듯 -> NLTK 미사용 처리
            # context=self.CONTEXT,
            supported_language=supported_language
        )

    def validate_result(self, pattern_text):
        """주민등록번호 유효성 검사"""
        clean_text = re.sub(r'[-\s]', '', pattern_text)
        if len(clean_text) != 13:
            return False

        # Checksum 검증을 건너뛰는 경우
        if not self.validate_checksum:
            return True

        # 체크섬 검증
        try:
            weights = [2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5]
            total = sum(int(clean_text[i]) * weights[i] for i in range(12))
            check_digit = (11 - (total % 11)) % 10
            return int(clean_text[12]) == check_digit
        except (ValueError, IndexError):
            return False

class KoreanBankAccountRecognizer(PatternRecognizer):
    """한국 은행 계좌번호 인식기"""

    PATTERNS = [
        Pattern(
            "KO_BANK_ACCOUNT_PATTERN",
            # 전화번호와 겹치는 부분에 대해 Negative Lookahead 패턴 사용
            r"\b(?!010[-\s]?\d{4}[-\s]?\d{4}\b)(?!\+?82[-\s]?10[-\s]?\d{4}[-\s]?\d{4}\b)\d{3,4}[-\s]?\d{2,6}[-\s]?\d{4,8}\b",
            0.7
        ),
    ]

    CONTEXT = ["계좌번호", "계좌", "은행", "예금", "적금", "account"]

    def __init__(self, supported_language="ko"):
        super().__init__(
            supported_entity="KO_BANK_ACCOUNT",
            patterns=self.PATTERNS,
            # (2025-08-31) KSH: Context를 사용하면 NLTK 모델을 적재하는 듯 -> NLTK 미사용 처리
            # context=self.CONTEXT,
            supported_language=supported_language
        )

class KoreanCreditCardRecognizer(PatternRecognizer):
    """한국 신용카드번호 인식기"""

    PATTERNS = [
        Pattern(
            "KO_CREDIT_CARD_PATTERN",
            r"\b(?:4\d{3}|5[1-5]\d{2}|3[47]\d{2})[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
            0.8
        ),
    ]

    CONTEXT = ["신용카드", "카드번호", "신용", "card"]

    def __init__(self, supported_language="ko"):
        super().__init__(
            supported_entity="KO_CREDIT_CARD",
            patterns=self.PATTERNS,
            # (2025-08-31) KSH: Context를 사용하면 NLTK 모델을 적재하는 듯 -> NLTK 미사용 처리
            # context=self.CONTEXT,
            supported_language=supported_language
        )
