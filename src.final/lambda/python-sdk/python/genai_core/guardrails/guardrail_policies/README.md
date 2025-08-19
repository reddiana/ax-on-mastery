한국 주민등록번호의 정규표현식과 검증 로직을 Python으로 구현하면 다음과 같습니다.
이를 사용하여 "builtin_policies.py" 파일의 PII 검증 로직을 구현할 수 있습니다.

```python
import re
from datetime import datetime

def validate_rrn(rrn):
    # 기본 형식 검사 (숫자와 '-' 구성)
    pattern = r'^(\d{6})-?(\d{7})$'
    match = re.match(pattern, rrn)
    
    if not match:
        return False, "잘못된 형식입니다."
    
    # '-' 제거하고 숫자만 추출
    numbers = match.group(1) + match.group(2)
    
    # 생년월일 검증
    year = int(numbers[0:2])
    month = int(numbers[2:4])
    day = int(numbers[4:6])
    gender = int(numbers[6])
    
    # 성별코드로 출생연도 판단
    if gender in [1, 2]:  # 1900년대 출생
        year += 1900
    elif gender in [3, 4]:  # 2000년대 출생
        year += 2000
    else:
        return False, "잘못된 성별코드입니다."
    
    # 날짜 유효성 검사
    try:
        datetime(year, month, day)
    except ValueError:
        return False, "잘못된 생년월일입니다."
    
    # 검증코드 확인
    multipliers = [2,3,4,5,6,7,8,9,2,3,4,5]
    sum = 0
    for i in range(12):
        sum += int(numbers[i]) * multipliers[i]
    
    check = (11 - (sum % 11)) % 10
    if check != int(numbers[12]):
        return False, "잘못된 검증코드입니다."
    
    return True, "유효한 주민등록번호입니다."

# 테스트
test_cases = [
    "960101-1234567",
    "9601011234567",
    "000101-3234567",
    "0001013234567",
    "960101-1234568",  # 잘못된 검증코드
    "960132-1234567",  # 잘못된 날짜
    "960101-5234567",  # 잘못된 성별코드
]

for rrn in test_cases:
    valid, message = validate_rrn(rrn)
    print(f"{rrn}: {message}")
```

이 코드는 다음을 검증합니다:

1. 기본 형식 검사
- 13자리 숫자 (하이픈 포함/미포함)
- 정규표현식: `^(\d{6})-?(\d{7})$`
    - `^`: 문자열 시작
    - `\d{6}`: 6자리 숫자
    - `-?`: 하이픈 있거나 없음
    - `\d{7}`: 7자리 숫자
    - `$`: 문자열 끝

2. 생년월일 유효성 검사
- 성별코드로 1900년대/2000년대 출생 구분
- 실제 존재하는 날짜인지 확인

3. 성별코드 검사
- 1,3: 남자 (1: 1900년대, 3: 2000년대)
- 2,4: 여자 (2: 1900년대, 4: 2000년대)

4. 검증코드 확인
- 마지막 자리는 앞 12자리로 계산된 검증코드
- 가중치를 곱한 합을 11로 나눈 나머지를 이용

이 코드는 주민등록번호의 모든 규칙을 검증하며, 오류 발생 시 구체적인 이유를 반환합니다.
