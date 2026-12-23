"""저장소: JSONL 파일을 읽고 쓴다. JSONL은 한 줄에 JSON 하나를 적는 형식이다."""

import heapq
import json
import os
import re
import tempfile
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TextIO

from .errors import AppError
from .models import Transaction

DEFAULT_CATEGORIES = ("food", "transport", "rent", "salary", "etc")
BLOCK_SIZE = 64 * 1024
ID_PATTERN = re.compile(r"TX-[0-9]{6,}")


@contextmanager
def atomic_writer(path: Path, newline: str = "\n") -> Iterator[TextIO]:
    """임시 파일에 모두 쓴 뒤 원본과 한 번에 바꾼다.

    쓰는 도중에 프로그램이 꺼져도 원본은 그대로 남는다.
    """
    if not path.parent.is_dir():
        raise AppError(f"폴더가 없습니다: {path.parent}", "폴더를 먼저 만들거나 다른 경로를 입력하세요.")
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with open(fd, "w", encoding="utf-8", newline=newline) as file:
            yield file
            file.flush()
            os.fsync(file.fileno())  # 디스크에 실제로 기록될 때까지 기다린다.
        os.replace(name, path)
    except BaseException:
        os.unlink(name)
        raise


def read_lines(path: Path) -> Iterator[bytes]:
    """파일의 앞에서부터 한 줄씩 내보낸다."""
    with open(path, "rb") as file:
        yield from file


def read_lines_reversed(path: Path) -> Iterator[bytes]:
    """파일의 끝에서부터 한 줄씩 내보낸다. 한 번에 BLOCK_SIZE만큼만 메모리에 올린다."""
    with open(path, "rb") as file:
        position = file.seek(0, os.SEEK_END)
        rest = b""  # 블록의 경계에서 잘린 줄의 뒷부분
        while position > 0:
            size = min(BLOCK_SIZE, position)
            position -= size
            file.seek(position)
            # 첫 조각은 앞 블록에서 이어지는 줄일 수 있으므로 남겨 둔다.
            rest, *lines = (file.read(size) + rest).split(b"\n")
            yield from reversed(lines)
        yield rest


def parse_rows(lines: Iterable[bytes], path: Path) -> Iterator[dict[str, Any]]:
    """줄을 하나씩 받아 dict로 바꿔 내보낸다. 빈 줄은 건너뛴다."""
    for line in lines:
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError
        except ValueError:
            raise damaged(path) from None
        yield row


def damaged(path: Path) -> AppError:
    return AppError(f"저장 파일에 읽을 수 없는 줄이 있습니다: {path}", "파일을 직접 고쳤다면 되돌리거나 백업 파일로 바꾸세요.")


def write_rows(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    with atomic_writer(path) as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


class TransactionRepository:
    """거래 파일. 항상 날짜가 오래된 순서로 저장해 둔다.

    이 순서 덕분에 끝에서부터 읽기만 하면 정렬 없이 최신순이 된다.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        path.touch()  # 파일이 없으면 빈 파일을 만든다.

    def _parse(self, lines: Iterable[bytes]) -> Iterator[Transaction]:
        for row in parse_rows(lines, self.path):
            try:
                tx = Transaction(**{**row, "tags": tuple(row["tags"])})
                if not (ID_PATTERN.fullmatch(tx.id) and isinstance(tx.amount, int)):
                    raise TypeError
            except (KeyError, TypeError):
                raise damaged(self.path) from None
            yield tx

    def oldest_first(self) -> Iterator[Transaction]:
        return self._parse(read_lines(self.path))

    def newest_first(self) -> Iterator[Transaction]:
        return self._parse(read_lines_reversed(self.path))

    def next_number(self) -> int:
        """가장 큰 번호의 다음 번호. id는 TX-000001 모양이다."""
        return max((int(tx.id.removeprefix("TX-")) for tx in self.oldest_first()), default=0) + 1

    def add_all(self, new: Iterable[Transaction]) -> None:
        """이미 정렬된 파일과 정렬한 새 거래를 합친다.

        heapq.merge는 양쪽에서 한 건씩 비교하므로 기존 파일을 메모리에 다 올리지 않는다.
        """
        added = sorted(new, key=lambda tx: tx.sort_key)
        merged = heapq.merge(self.oldest_first(), added, key=lambda tx: tx.sort_key)
        self._write(merged)

    def rewrite(self, change: Callable[[Transaction], Transaction | None]) -> None:
        """모든 거래에 change를 적용해 다시 쓴다. None을 돌려준 거래는 지워진다.

        날짜가 바뀌지 않는 변경에만 쓴다. 날짜가 바뀌면 정렬 순서가 깨진다.
        """
        self._write(new for tx in self.oldest_first() if (new := change(tx)) is not None)

    def replace(self, updated: Transaction) -> None:
        """같은 id의 거래를 빼고 새 내용을 알맞은 날짜 위치에 넣는다."""
        others = (tx for tx in self.oldest_first() if tx.id != updated.id)
        self._write(heapq.merge(others, [updated], key=lambda tx: tx.sort_key))

    def _write(self, transactions: Iterable[Transaction]) -> None:
        # vars(tx)는 dataclass의 필드를 dict로 돌려준다.
        write_rows(self.path, (vars(tx) for tx in transactions))


class CategoryStore:
    """카테고리 파일. 비어 있으면 기본 카테고리를 만든다."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.touch()
        if not self.all():
            self.save(DEFAULT_CATEGORIES)

    def all(self) -> list[str]:
        try:
            return [row["name"] for row in parse_rows(read_lines(self.path), self.path)]
        except KeyError:
            raise damaged(self.path) from None

    def save(self, names: Iterable[str]) -> None:
        write_rows(self.path, ({"name": name} for name in names))


class BudgetStore:
    """월별 예산 파일."""

    def __init__(self, path: Path) -> None:
        self.path = path
        path.touch()

    def all(self) -> dict[str, int]:
        try:
            return {row["month"]: row["amount"] for row in parse_rows(read_lines(self.path), self.path)}
        except KeyError:
            raise damaged(self.path) from None

    def set(self, month: str, amount: int) -> None:
        budgets = {**self.all(), month: amount}
        write_rows(self.path, ({"month": key, "amount": budgets[key]} for key in sorted(budgets)))
