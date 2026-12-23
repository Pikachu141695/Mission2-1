"""CLI: 명령을 해석하고, 입력을 받고, 결과를 출력한다. 계산과 저장은 서비스에 맡긴다."""

import argparse
import logging
import re
import unicodedata
from collections.abc import Callable, Iterable
from itertools import islice
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from .decorators import handle_errors, log_run
from .errors import AppError
from .models import (
    Transaction, parse_amount, parse_category, parse_date, parse_memo, parse_month, parse_tags, parse_type,
)
from .service import BudgetService, Filter

T = TypeVar("T")


# 입력과 출력 도우미


def ask(prompt: str, parse: Callable[[str], T]) -> T:
    """올바른 값이 들어올 때까지 다시 묻는다."""
    while True:
        try:
            return parse(input(prompt))
        except AppError as error:
            print(f"[오류] {error.message}\n[힌트] {error.hint}")


def pad(text: str, width: int) -> str:
    """한글처럼 두 칸을 차지하는 글자를 고려해 오른쪽을 공백으로 채운다."""
    used = sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)
    return text + " " * (width - used)


def print_transactions(transactions: Iterable[Transaction]) -> None:
    """한 건을 받을 때마다 바로 출력한다. 전체를 모으지 않으므로 칸 너비는 고정값이다."""
    empty = True
    for tx in transactions:
        empty = False
        tags = " ".join(f"#{tag}" for tag in tx.tags)
        line = f"{tx.id} | {tx.date} | {tx.type:<7} | {pad(tx.category, 12)} | {tx.amount:>12} | {tx.memo} {tags}"
        print(line.rstrip())
    if empty:
        print("거래가 없습니다.")


# 명령마다 함수 하나. 이름은 cmd_ 뒤에 명령 이름을 붙인다.


@log_run
def cmd_add(service: BudgetService, args: argparse.Namespace) -> None:
    tx = service.add(
        date=ask("날짜(YYYY-MM-DD): ", parse_date),
        type=ask("타입(income/expense): ", parse_type),
        category=ask(f"카테고리({', '.join(service.categories.all())}): ", service.check_category),
        amount=ask("금액(양수): ", parse_amount),
        memo=ask("메모(선택): ", parse_memo),
        tags=ask("태그(쉼표로 구분, 없으면 엔터): ", parse_tags),
    )
    print(f"[저장 완료] id={tx.id}")


@log_run
def cmd_list(service: BudgetService, args: argparse.Namespace) -> None:
    # islice는 limit건을 받으면 멈추므로 파일의 나머지는 읽지 않는다.
    print_transactions(islice(service.search(Filter()), args.limit))


@log_run
def cmd_search(service: BudgetService, args: argparse.Namespace) -> None:
    print_transactions(service.search(Filter(
        date_from=args.date_from, date_to=args.date_to, category=args.category,
        type=args.type, keyword=args.q, tag=args.tag,
    )))


@log_run
def cmd_summary(service: BudgetService, args: argparse.Namespace) -> None:
    summary = service.summarize(args.month, args.top)
    if summary.count == 0:
        print(f"{args.month} 데이터 없음")
    else:
        print(f"총 수입: {summary.income}원\n총 지출: {summary.expense}원\n잔액: {summary.balance}원")
    if summary.budget is not None:
        print(f"예산: {summary.budget}원 (사용률 {summary.expense / summary.budget:.1%})")
        if summary.expense > summary.budget:
            print(f"[경고] 예산을 {summary.expense - summary.budget}원 초과했습니다.")
    if summary.top_expenses:
        print(f"\n지출 TOP {args.top}")
        for rank, (category, amount) in enumerate(summary.top_expenses, start=1):
            print(f"{rank}) {category} {amount}원")


@log_run
def cmd_budget_set(service: BudgetService, args: argparse.Namespace) -> None:
    service.budgets.set(args.month, args.amount)
    print(f"[저장 완료] {args.month} 예산 {args.amount}원")


@log_run
def cmd_budget_list(service: BudgetService, args: argparse.Namespace) -> None:
    budgets = service.budgets.all()
    for month, amount in budgets.items():
        print(f"{month} {amount}원")
    if not budgets:
        print("설정된 예산이 없습니다.")


@log_run
def cmd_category_add(service: BudgetService, args: argparse.Namespace) -> None:
    # 이름을 함께 적지 않으면 대화형으로 묻는다.
    name = args.name or ask("카테고리명: ", parse_category)
    service.add_category(name)
    print(f"[저장 완료] category={name}")


@log_run
def cmd_category_list(service: BudgetService, args: argparse.Namespace) -> None:
    for name in service.categories.all():
        print(f"- {name}")


@log_run
def cmd_category_remove(service: BudgetService, args: argparse.Namespace) -> None:
    service.remove_category(args.name, args.replace_with)
    print(f"[삭제 완료] category={args.name}")


@log_run
def cmd_update(service: BudgetService, args: argparse.Namespace) -> None:
    # 입력하지 않은 옵션은 None이다. 빈 문자열은 메모나 태그를 지우라는 뜻이라 남긴다.
    names = ("date", "type", "category", "amount", "memo", "tags")
    changes: dict[str, Any] = {name: getattr(args, name) for name in names if getattr(args, name) is not None}
    if "category" in changes:
        service.check_category(changes["category"])
    print_transactions([service.update(args.id, changes)])
    print(f"[수정 완료] id={args.id}")


@log_run
def cmd_delete(service: BudgetService, args: argparse.Namespace) -> None:
    service.delete(args.id)
    print(f"[삭제 완료] id={args.id}")


@log_run
def cmd_import(service: BudgetService, args: argparse.Namespace) -> None:
    result = service.import_csv(args.source)
    for reason in result.skipped:
        print(f"[건너뜀] {reason}")
    print(f"[완료] imported={result.imported}, skipped={len(result.skipped)}")


@log_run
def cmd_export(service: BudgetService, args: argparse.Namespace) -> None:
    if not (args.month or args.date_from or args.date_to):
        raise AppError("내보낼 기간이 없습니다.", "--month YYYY-MM 또는 --from, --to를 입력하세요.")
    count = service.export_csv(args.out, Filter(month=args.month, date_from=args.date_from, date_to=args.date_to))
    print(f"[완료] {args.out} ({count} records)")


@log_run
def cmd_backup(service: BudgetService, args: argparse.Namespace) -> None:
    print(f"[완료] {service.backup()}")


# 명령과 옵션 정의


class Parser(argparse.ArgumentParser):
    """argparse의 영어 오류 대신 원인과 힌트를 내는 파서."""

    def error(self, message: str) -> NoReturn:
        raise AppError(f"명령을 이해하지 못했습니다: {message}", f"{self.prog} --help로 사용 방법을 확인하세요.")


def positive_int(text: str) -> int:
    if not re.fullmatch(r"[0-9]{1,9}", text) or int(text) == 0:
        raise AppError(f"1 이상의 정수여야 합니다 (최대 9자리): {text}", "예: 10")
    return int(text)


def build_parser() -> Parser:
    # 모든 명령이 함께 쓰는 옵션. 명령 앞과 뒤 어디에 적어도 된다.
    # SUPPRESS가 없으면 뒤쪽 파서의 기본값이 앞에 적은 값을 덮어쓴다.
    common = Parser(add_help=False)
    common.add_argument("--data-dir", type=Path, default=argparse.SUPPRESS, help="저장 폴더 (기본: ./data)")

    parser = Parser(prog="python -m budget_app", description="터미널에서 쓰는 용돈 기입장", parents=[common], allow_abbrev=False)
    commands = parser.add_subparsers(title="명령", metavar="<command>", required=True)

    def command(group: Any, name: str, run: Callable[..., None], text: str) -> argparse.ArgumentParser:
        sub: argparse.ArgumentParser = group.add_parser(name, help=text, description=text, parents=[common], allow_abbrev=False)
        sub.set_defaults(run=run)
        return sub

    def group(name: str, text: str) -> Any:
        sub = commands.add_parser(name, help=text, description=text, parents=[common], allow_abbrev=False)
        return sub.add_subparsers(title="명령", metavar="<command>", required=True)

    def add_period(sub: argparse.ArgumentParser) -> None:
        # from은 파이썬 예약어라 args.from으로 쓸 수 없어 이름을 바꾼다.
        sub.add_argument("--from", dest="date_from", type=parse_date, metavar="YYYY-MM-DD", help="시작 날짜")
        sub.add_argument("--to", dest="date_to", type=parse_date, metavar="YYYY-MM-DD", help="끝 날짜")

    command(commands, "add", cmd_add, "거래 추가 (대화형)")

    sub = command(commands, "list", cmd_list, "최신순 거래 목록")
    sub.add_argument("--limit", type=positive_int, default=10, metavar="N", help="보여 줄 건수 (기본: 10)")

    sub = command(commands, "search", cmd_search, "조건으로 거래 검색 (최신순)")
    add_period(sub)
    sub.add_argument("--category", help="카테고리")
    sub.add_argument("--type", type=parse_type, metavar="income|expense", help="타입")
    sub.add_argument("--q", metavar="KEYWORD", help="메모에 들어 있는 글자")
    sub.add_argument("--tag", help="태그")

    sub = command(commands, "summary", cmd_summary, "월별 요약")
    sub.add_argument("--month", type=parse_month, required=True, metavar="YYYY-MM", help="요약할 달")
    sub.add_argument("--top", type=positive_int, default=3, metavar="N", help="지출이 큰 카테고리 수 (기본: 3)")

    budget = group("budget", "월 예산 설정과 조회")
    sub = command(budget, "set", cmd_budget_set, "월 예산 저장")
    sub.add_argument("--month", type=parse_month, required=True, metavar="YYYY-MM", help="예산을 정할 달")
    sub.add_argument("--amount", type=parse_amount, required=True, help="예산 금액")
    command(budget, "list", cmd_budget_list, "저장된 예산 목록")

    category = group("category", "카테고리 관리")
    sub = command(category, "add", cmd_category_add, "카테고리 추가")
    sub.add_argument("name", nargs="?", type=parse_category, help="이름 (생략하면 물어봄)")
    command(category, "list", cmd_category_list, "카테고리 목록")
    sub = command(category, "remove", cmd_category_remove, "카테고리 삭제")
    sub.add_argument("name", help="지울 카테고리")
    sub.add_argument("--replace-with", metavar="CATEGORY", help="사용 중일 때 거래를 옮길 카테고리")

    sub = command(commands, "update", cmd_update, "거래 수정 (적은 옵션만 바뀜)")
    sub.add_argument("--id", required=True, help="수정할 거래의 id")
    sub.add_argument("--date", type=parse_date, metavar="YYYY-MM-DD", help="날짜")
    sub.add_argument("--type", type=parse_type, metavar="income|expense", help="타입")
    sub.add_argument("--category", help="카테고리")
    sub.add_argument("--amount", type=parse_amount, help="금액")
    sub.add_argument("--memo", type=parse_memo, help='메모 (""이면 지움)')
    sub.add_argument("--tags", type=parse_tags, help='쉼표로 구분한 태그 (""이면 지움)')

    sub = command(commands, "delete", cmd_delete, "거래 삭제")
    sub.add_argument("--id", required=True, help="삭제할 거래의 id")

    sub = command(commands, "import", cmd_import, "CSV에서 거래 가져오기")
    sub.add_argument("--from", dest="source", type=Path, required=True, metavar="CSV", help="읽을 CSV 파일")

    sub = command(commands, "export", cmd_export, "거래를 CSV로 내보내기 (기간 필수)")
    sub.add_argument("--out", type=Path, required=True, metavar="CSV", help="만들 CSV 파일")
    sub.add_argument("--month", type=parse_month, metavar="YYYY-MM", help="내보낼 달")
    add_period(sub)

    command(commands, "backup", cmd_backup, "저장 파일 백업")
    return parser


@handle_errors
def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    service = BudgetService(getattr(args, "data_dir", Path("data")))
    logging.basicConfig(
        filename=service.data_dir / "app.log", encoding="utf-8",
        format="%(asctime)s %(message)s", level=logging.INFO,
    )
    args.run(service, args)
