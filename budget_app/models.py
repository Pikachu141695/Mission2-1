"""모델: 데이터의 모양과 값 검증 규칙. 파일이나 화면은 모른다."""

import re
from dataclasses import dataclass
from datetime import date

from .errors import AppError

TYPES = ("income", "expense")


# frozen=True: 만든 뒤에는 값을 바꿀 수 없다. 수정할 때는 새 객체를 만든다.
@dataclass(frozen=True)
class Transaction:
    """거래 한 건."""

    id: str
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: tuple[str, ...] = ()

    @property
    def sort_key(self) -> tuple[str, str]:
        """정렬 기준. YYYY-MM-DD는 글자 순서가 곧 날짜 순서라 문자열로 비교해도 된다."""
        return (self.date, self.id)


# 아래 parse_ 함수들은 문자열을 받아 검증된 값을 돌려주고, 잘못된 값이면 AppError를 낸다.
# 대화형 입력, 옵션, CSV 가져오기가 모두 이 함수를 써서 규칙이 한곳에만 있다.


def parse_date(text: str) -> str:
    text = text.strip()
    try:
        # 모양(숫자 4-2-2)과 실제로 있는 날짜인지를 둘 다 확인한다.
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
            raise ValueError
        date.fromisoformat(text)
    except ValueError:
        raise AppError("날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).", "예: 2024-01-15") from None
    return text


def parse_month(text: str) -> str:
    text = text.strip()
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", text):
        raise AppError("월 형식이 올바르지 않습니다 (YYYY-MM).", "예: 2024-01")
    return text


def parse_type(text: str) -> str:
    text = text.strip().lower()
    if text not in TYPES:
        raise AppError("타입은 income 또는 expense여야 합니다.", "수입은 income, 지출은 expense를 입력하세요.")
    return text


def parse_amount(text: str) -> int:
    text = text.strip()
    if not re.fullmatch(r"[0-9]{1,15}", text) or int(text) == 0:
        raise AppError("금액은 0보다 큰 정수여야 합니다 (최대 15자리).", "쉼표 없이 숫자만 입력하세요. 예: 15000")
    return int(text)


def parse_category(text: str) -> str:
    text = text.strip()
    if not text or len(text) > 20 or not text.isprintable():
        raise AppError("카테고리 이름은 1자 이상 20자 이하여야 합니다.", "예: food")
    return text


def parse_memo(text: str) -> str:
    # 줄바꿈이 들어오면 목록이 깨지므로 연속된 공백과 줄바꿈을 한 칸으로 바꾼다.
    return " ".join(text.split())


def parse_tags(text: str) -> tuple[str, ...]:
    tags = (parse_memo(tag) for tag in text.split(","))
    # dict는 넣은 순서를 지키면서 중복을 없애 준다.
    return tuple(dict.fromkeys(tag for tag in tags if tag))
