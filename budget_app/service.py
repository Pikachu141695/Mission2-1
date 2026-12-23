"""서비스: 가계부의 규칙. 저장소를 조합해 기능을 만들고, 화면 출력은 하지 않는다."""

import csv
import shutil
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

from .errors import AppError
from .models import Transaction, parse_amount, parse_category, parse_date, parse_memo, parse_tags, parse_type
from .storage import BudgetStore, CategoryStore, TransactionRepository, atomic_writer

CSV_COLUMNS = ("date", "type", "category", "amount", "memo", "tags")
CSV_REQUIRED = CSV_COLUMNS[:4]


@dataclass(frozen=True)
class Filter:
    """검색 조건. None인 조건은 검사하지 않는다."""

    date_from: str | None = None
    date_to: str | None = None
    month: str | None = None
    category: str | None = None
    type: str | None = None
    keyword: str | None = None
    tag: str | None = None

    def __post_init__(self) -> None:
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise AppError("시작 날짜가 끝 날짜보다 늦습니다.", "--from과 --to의 순서를 확인하세요.")

    def matches(self, tx: Transaction) -> bool:
        return (
            (self.date_from is None or tx.date >= self.date_from)
            and (self.date_to is None or tx.date <= self.date_to)
            and (self.month is None or tx.date.startswith(self.month))
            and (self.category is None or tx.category == self.category)
            and (self.type is None or tx.type == self.type)
            and (self.keyword is None or self.keyword.lower() in tx.memo.lower())
            and (self.tag is None or self.tag in tx.tags)
        )


@dataclass(frozen=True)
class Summary:
    """한 달 요약."""

    count: int
    income: int
    expense: int
    top_expenses: list[tuple[str, int]]
    budget: int | None

    @property
    def balance(self) -> int:
        return self.income - self.expense


@dataclass(frozen=True)
class ImportResult:
    imported: int
    skipped: list[str]  # 건너뛴 줄마다 이유 한 줄


class BudgetService:
    """CLI가 부르는 기능 모음."""

    def __init__(self, data_dir: Path) -> None:
        data_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = data_dir
        self.transactions = TransactionRepository(data_dir / "transactions.jsonl")
        self.categories = CategoryStore(data_dir / "categories.jsonl")
        self.budgets = BudgetStore(data_dir / "budgets.jsonl")

    # 거래

    def check_category(self, name: str) -> str:
        """등록된 카테고리인지 확인한다."""
        name = parse_category(name)
        names = self.categories.all()
        if name not in names:
            raise AppError(
                f"등록되지 않은 카테고리입니다: {name}",
                f"등록된 카테고리: {', '.join(names)}. 새로 만들려면 category add를 실행하세요.",
            )
        return name

    def add(self, *, date: str, type: str, category: str, amount: int, memo: str, tags: tuple[str, ...]) -> Transaction:
        tx = Transaction(
            id=make_id(self.transactions.next_number()),
            type=type, date=date, amount=amount, category=category, memo=memo, tags=tags,
        )
        self.transactions.add_all([tx])
        return tx

    def search(self, condition: Filter) -> Iterator[Transaction]:
        """조건에 맞는 거래를 최신순으로 한 건씩 내보낸다."""
        return (tx for tx in self.transactions.newest_first() if condition.matches(tx))

    def get(self, tx_id: str) -> Transaction:
        for tx in self.transactions.newest_first():
            if tx.id == tx_id:
                return tx  # 찾으면 바로 끝나므로 나머지는 읽지 않는다.
        raise AppError(f"없는 데이터입니다: {tx_id}", "list 또는 search로 id를 확인하세요.")

    def update(self, tx_id: str, changes: dict[str, Any]) -> Transaction:
        if not changes:
            raise AppError("수정할 내용이 없습니다.", "예: update --id TX-000001 --amount 12000")
        updated = replace(self.get(tx_id), **changes)
        self.transactions.replace(updated)
        return updated

    def delete(self, tx_id: str) -> None:
        self.get(tx_id)  # 없는 id면 여기서 오류가 난다.
        self.transactions.rewrite(lambda tx: None if tx.id == tx_id else tx)

    # 요약과 예산

    def summarize(self, month: str, top: int) -> Summary:
        """거래를 한 번만 훑으면서 합계를 쌓는다."""
        totals: Counter[str] = Counter()
        by_category: Counter[str] = Counter()
        count = 0
        for tx in self.search(Filter(month=month)):
            count += 1
            totals[tx.type] += tx.amount
            if tx.type == "expense":
                by_category[tx.category] += tx.amount
        return Summary(count, totals["income"], totals["expense"], by_category.most_common(top), self.budgets.all().get(month))

    # 카테고리

    def add_category(self, name: str) -> None:
        names = self.categories.all()
        if name in names:
            raise AppError(f"이미 있는 카테고리입니다: {name}", "category list로 목록을 확인하세요.")
        self.categories.save([*names, name])

    def remove_category(self, name: str, replacement: str | None) -> None:
        """사용 중인 카테고리는 대체 카테고리를 받아야 지울 수 있다."""
        names = self.categories.all()
        self.check_category(name)
        if len(names) == 1:
            raise AppError("마지막 카테고리는 지울 수 없습니다.", "다른 카테고리를 먼저 추가하세요.")
        if replacement is not None:
            self.check_category(replacement)
            if replacement == name:
                raise AppError("대체 카테고리가 지울 카테고리와 같습니다.", "다른 카테고리를 고르세요.")
        if any(tx.category == name for tx in self.transactions.oldest_first()):
            if replacement is None:
                raise AppError(
                    f"사용 중인 카테고리입니다: {name}",
                    f"거래를 옮기려면 category remove {name} --replace-with <카테고리>를 실행하세요.",
                )
            # 거래를 먼저 옮긴다. 중간에 꺼져도 없는 카테고리를 쓰는 거래가 생기지 않는다.
            self.transactions.rewrite(lambda tx: replace(tx, category=replacement) if tx.category == name else tx)
        self.categories.save(other for other in names if other != name)

    # 가져오기, 내보내기, 백업

    def import_csv(self, path: Path) -> ImportResult:
        """올바른 줄은 모아서 한 번에 저장하고, 잘못된 줄은 이유를 남기고 건너뛴다."""
        number = self.transactions.next_number()
        imported: list[Transaction] = []
        skipped: list[str] = []
        try:
            # utf-8-sig: 엑셀이 파일 앞에 붙이는 표시(BOM)가 있어도 읽는다.
            with open(path, encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                missing = [name for name in CSV_REQUIRED if name not in (reader.fieldnames or [])]
                if missing:
                    raise AppError(f"CSV에 필요한 열이 없습니다: {', '.join(missing)}", f"첫 줄은 {','.join(CSV_COLUMNS)}여야 합니다.")
                for row in reader:
                    try:
                        imported.append(self._from_csv(make_id(number + len(imported)), row))
                    except AppError as error:
                        skipped.append(f"{reader.line_num}번째 줄: {error.message}")
        except (UnicodeDecodeError, csv.Error):
            raise AppError(f"CSV로 읽을 수 없는 파일입니다: {path}", "UTF-8 CSV로 다시 저장하세요.") from None
        if imported:
            self.transactions.add_all(imported)
        return ImportResult(len(imported), skipped)

    def _from_csv(self, tx_id: str, row: dict[str, str | None]) -> Transaction:
        # 칸이 모자란 줄은 값이 None이므로 빈 문자열로 바꿔 검증한다.
        cell = {name: row.get(name) or "" for name in CSV_COLUMNS}
        return Transaction(
            id=tx_id,
            type=parse_type(cell["type"]),
            date=parse_date(cell["date"]),
            amount=parse_amount(cell["amount"]),
            category=self.check_category(cell["category"]),
            memo=parse_memo(cell["memo"]),
            tags=parse_tags(cell["tags"]),
        )

    def export_csv(self, path: Path, condition: Filter) -> int:
        count = 0
        with atomic_writer(path, newline="") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(CSV_COLUMNS)
            for tx in self.transactions.oldest_first():
                if condition.matches(tx):
                    writer.writerow([tx.date, tx.type, tx.category, tx.amount, tx.memo, ",".join(tx.tags)])
                    count += 1
        return count

    def backup(self) -> Path:
        """저장 파일 3개를 시각이 적힌 폴더에 복사한다."""
        target = self.data_dir / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        target.mkdir(parents=True)
        for store in (self.transactions, self.categories, self.budgets):
            shutil.copy2(store.path, target)
        return target


def make_id(number: int) -> str:
    return f"TX-{number:06d}"
