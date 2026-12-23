"""실행: python -m unittest

임시 폴더에 저장하므로 실제 data 폴더는 건드리지 않는다.
"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from budget_app import storage
from budget_app.cli import main


class CliTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        # 로그 파일이 열린 채로 남으면 윈도우에서 임시 폴더를 지울 수 없다.
        patcher = patch("budget_app.cli.logging.basicConfig")
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_app(self, *args: str, answers: tuple[str, ...] = ()) -> tuple[int, str]:
        """명령을 실행하고 (종료 코드, 화면에 나온 글)을 돌려준다. answers는 input()에 차례로 들어간다."""
        screen = io.StringIO()
        with (
            patch("builtins.input", side_effect=answers),
            contextlib.redirect_stdout(screen),
            contextlib.redirect_stderr(screen),
        ):
            code = main(["--data-dir", str(self.dir / "data"), *args])
        return code, screen.getvalue()

    def add(self, date: str, type: str, category: str, amount: str, memo: str = "", tags: str = "") -> None:
        code, text = self.run_app("add", answers=(date, type, category, amount, memo, tags))
        self.assertEqual(code, 0, text)

    def add_samples(self) -> None:
        self.add("2024-01-15", "expense", "food", "15000", "점심", "meal")  # TX-000001
        self.add("2024-01-10", "income", "salary", "300000", "용돈")  # TX-000002
        self.add("2024-02-01", "expense", "transport", "20000", "버스", "meal,trip")  # TX-000003

    def ids(self, *args: str) -> list[str]:
        """출력된 거래의 id만 순서대로 뽑는다."""
        return [line.split()[0] for line in self.run_app(*args)[1].splitlines() if line.startswith("TX-")]

    def test_first_run_creates_three_files(self) -> None:
        self.assertIn("거래가 없습니다.", self.run_app("list")[1])
        names = sorted(path.name for path in (self.dir / "data").glob("*.jsonl"))
        self.assertEqual(names, ["budgets.jsonl", "categories.jsonl", "transactions.jsonl"])

    def test_add_asks_again_after_wrong_value(self) -> None:
        answers = ("2024-13-40", "2024-01-15", "gift", "expense", "none", "food", "0", "-1", "1000", "", "")
        code, text = self.run_app("add", answers=answers)
        self.assertEqual(code, 0)
        self.assertEqual(text.count("[오류]"), 5)
        self.assertIn("id=TX-000001", text)

    def test_list_is_newest_first_with_limit(self) -> None:
        self.add_samples()
        self.assertEqual(self.ids("list"), ["TX-000003", "TX-000001", "TX-000002"])
        self.assertEqual(self.ids("list", "--limit", "1"), ["TX-000003"])

    def test_search_conditions(self) -> None:
        self.add_samples()
        self.assertEqual(self.ids("search", "--from", "2024-01-15"), ["TX-000003", "TX-000001"])
        self.assertEqual(self.ids("search", "--to", "2024-01-15"), ["TX-000001", "TX-000002"])
        self.assertEqual(self.ids("search", "--category", "food"), ["TX-000001"])
        self.assertEqual(self.ids("search", "--type", "income"), ["TX-000002"])
        self.assertEqual(self.ids("search", "--q", "버스"), ["TX-000003"])
        self.assertEqual(self.ids("search", "--tag", "meal", "--to", "2024-01-31"), ["TX-000001"])

    def test_summary_and_budget(self) -> None:
        self.add_samples()
        self.run_app("budget", "set", "--month", "2024-01", "--amount", "10000")
        text = self.run_app("summary", "--month", "2024-01")[1]
        for expected in ("총 수입: 300000원", "총 지출: 15000원", "잔액: 285000원", "사용률 150.0%", "5000원 초과", "1) food 15000원"):
            self.assertIn(expected, text)
        self.assertIn("2023-01 데이터 없음", self.run_app("summary", "--month", "2023-01")[1])

    def test_update_moves_to_new_date(self) -> None:
        self.add_samples()
        code, text = self.run_app("update", "--id", "TX-000001", "--date", "2024-03-01", "--memo", "")
        self.assertEqual(code, 0)
        self.assertNotIn("점심", text)
        self.assertEqual(self.ids("list"), ["TX-000001", "TX-000003", "TX-000002"])

    def test_delete(self) -> None:
        self.add_samples()
        self.assertEqual(self.run_app("delete", "--id", "TX-000001")[0], 0)
        self.assertEqual(self.ids("list"), ["TX-000003", "TX-000002"])

    def test_unknown_id(self) -> None:
        for args in (("delete", "--id", "TX-9"), ("update", "--id", "TX-9", "--amount", "1")):
            code, text = self.run_app(*args)
            self.assertEqual(code, 1)
            self.assertIn("없는 데이터입니다", text)

    def test_category_in_use_needs_replacement(self) -> None:
        self.add_samples()
        self.assertEqual(self.run_app("category", "remove", "food")[0], 1)
        self.assertEqual(self.run_app("category", "remove", "food", "--replace-with", "etc")[0], 0)
        self.assertNotIn("food", self.run_app("category", "list")[1])
        self.assertEqual(self.ids("search", "--category", "etc"), ["TX-000001"])

    def test_export_then_import(self) -> None:
        self.add_samples()
        out = self.dir / "out.csv"
        self.assertIn("(2 records)", self.run_app("export", "--out", str(out), "--month", "2024-01")[1])
        self.assertIn("imported=2, skipped=0", self.run_app("import", "--from", str(out))[1])
        self.assertEqual(len(self.ids("list")), 5)
        self.assertEqual(self.run_app("export", "--out", str(out))[0], 1)

    def test_import_skips_bad_rows(self) -> None:
        source = self.dir / "in.csv"
        source.write_text("date,type,category,amount,memo,tags\n2024-01-01,expense,food,100,,\n2024-01-01,expense,none,100,,\n", "utf-8")
        text = self.run_app("import", "--from", str(source))[1]
        self.assertIn("3번째 줄: 등록되지 않은 카테고리입니다: none", text)
        self.assertIn("imported=1, skipped=1", text)

    def test_damaged_file_is_reported_and_kept(self) -> None:
        self.add_samples()
        path = self.dir / "data" / "transactions.jsonl"
        path.write_text(path.read_text("utf-8") + "{broken\n", "utf-8")
        before = path.read_bytes()
        code, text = self.run_app("delete", "--id", "TX-000002")
        self.assertEqual(code, 1)
        self.assertIn("읽을 수 없는 줄", text)
        self.assertEqual(path.read_bytes(), before)

    def test_reversed_reader_handles_block_borders(self) -> None:
        path = self.dir / "lines.txt"
        path.write_text("가나다\n\n라\n마바사아자차카", "utf-8")
        expected = [line.rstrip(b"\n") for line in storage.read_lines(path)][::-1]
        # 블록이 아주 작아서 한글 한 글자의 중간에서 잘려도 줄이 온전해야 한다.
        for size in range(1, 12):
            with self.subTest(size=size), patch.object(storage, "BLOCK_SIZE", size):
                self.assertEqual(list(storage.read_lines_reversed(path)), expected)

    def test_write_failure_keeps_original(self) -> None:
        path = self.dir / "file.jsonl"
        path.write_text("원본", "utf-8")
        with self.assertRaises(RuntimeError), storage.atomic_writer(path) as file:
            file.write("새 내용")
            raise RuntimeError
        self.assertEqual(path.read_text("utf-8"), "원본")
        self.assertEqual(len(list(self.dir.iterdir())), 1)


if __name__ == "__main__":
    unittest.main()
