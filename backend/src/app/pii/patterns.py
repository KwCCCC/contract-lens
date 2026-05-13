import re

NAME_PATTERN: re.Pattern[str] = re.compile(
    r"(?<![가-힣])[가-힣]{2,4}(?![가-힣])",
    re.UNICODE,
)

PHONE_PATTERN: re.Pattern[str] = re.compile(
    r"\b(?:01[016789]|02|0[3-9]\d)-\d{3,4}-\d{4}\b",
    re.UNICODE,
)

EMAIL_PATTERN: re.Pattern[str] = re.compile(
    r"\b[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
    re.UNICODE,
)

RRN_PATTERN: re.Pattern[str] = re.compile(
    r"\b\d{6}-[1-4]\d{6}\b",
    re.UNICODE,
)

CARD_PATTERN: re.Pattern[str] = re.compile(
    r"\b\d{4}[\s\-]\d{4}[\s\-]\d{4}[\s\-]\d{4}\b",
    re.UNICODE,
)

ACCOUNT_PATTERN: re.Pattern[str] = re.compile(
    r"\b\d{3,}-\d{2,}-\d{4,}\b",
    re.UNICODE,
)

BIZ_NUMBER_PATTERN: re.Pattern[str] = re.compile(
    r"\b\d{3}-\d{2}-\d{5}\b",
    re.UNICODE,
)

PASSPORT_PATTERN: re.Pattern[str] = re.compile(
    r"\b[A-Z]\d{8}\b",
    re.UNICODE,
)

ADDRESS_PATTERN: re.Pattern[str] = re.compile(
    r"(?:서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주)"
    r"(?:특별시|광역시|특별자치시|도|특별자치도)?"
    r"\s*[가-힣]+(?:시|군|구)\s+[가-힣]+(?:로|길)\s*\d+",
    re.UNICODE,
)

ROAD_ADDRESS_PATTERN: re.Pattern[str] = re.compile(
    r"[가-힣]+(?:로|길)\s+\d+",
    re.UNICODE,
)
