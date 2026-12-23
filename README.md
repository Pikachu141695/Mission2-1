# Mission 2-1 · 나만의 용돈 기입장

터미널에서 수입과 지출을 기록하는 Python 프로그램입니다. 표준 라이브러리만 쓰므로 따로 설치할 것이 없습니다.

- 저장소: <https://github.com/Pikachu141695/Mission2-1>
- 필요한 버전: Python 3.10 이상
- 확인한 버전: Python 3.11, 3.13

## 실행 방법

```bash
git clone https://github.com/Pikachu141695/Mission2-1.git
cd Mission2-1
python -m budget_app --help
```

모든 명령은 `--help`로 사용 방법을 볼 수 있습니다. 시험은 `python -m unittest`로 실행합니다.

## 명령

| 명령 | 하는 일 | 옵션 |
| --- | --- | --- |
| `add` | 거래 추가. 항목을 차례로 묻고, 잘못된 값은 다시 묻습니다. | 없음 (대화형) |
| `list` | 최신순 목록 | `--limit N` (기본 10) |
| `search` | 조건 검색, 최신순 | `--from`, `--to`, `--category`, `--type`, `--q`, `--tag` |
| `summary` | 월별 요약과 예산 사용률 | `--month YYYY-MM` (필수), `--top N` (기본 3) |
| `budget set` | 월 예산 저장 | `--month`, `--amount` (둘 다 필수) |
| `budget list` | 저장된 예산 조회 | 없음 |
| `category add` | 카테고리 추가. 이름을 생략하면 묻습니다. | 이름 |
| `category list` | 카테고리 목록 | 없음 |
| `category remove` | 카테고리 삭제. 사용 중이면 막습니다. | 이름, `--replace-with` (거래를 옮길 카테고리) |
| `update` | 거래 수정. **옵션 방식**이며 적은 옵션만 바뀝니다. | `--id` (필수), `--date`, `--type`, `--category`, `--amount`, `--memo`, `--tags` |
| `delete` | 거래 삭제 | `--id` (필수) |
| `import` | CSV에서 가져오기 | `--from` (필수) |
| `export` | CSV로 내보내기 | `--out` (필수), `--month` 또는 `--from`, `--to` 중 하나 이상 |
| `backup` | 저장 파일 3개를 복사 | 없음 |

`--data-dir <폴더>`는 모든 명령에서 쓸 수 있습니다. 메모나 태그를 지우려면 `update --id <id> --memo ""`처럼 빈 값을 넣습니다.

## 실행 기록

2026-12-23에 빈 폴더에서 차례로 실행한 결과입니다. `import.csv`에는 올바른 줄 3개와 날짜가 잘못된 줄 1개를 넣었습니다.

```text
$ python -m budget_app import --from import.csv
[건너뜀] 5번째 줄: 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[완료] imported=3, skipped=1

$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-13-40
[오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[힌트] 예: 2024-01-15
날짜(YYYY-MM-DD): 2024-01-20
타입(income/expense): expense
카테고리(food, transport, rent, salary, etc): food
금액(양수): 30000
메모(선택): 저녁
태그(쉼표로 구분, 없으면 엔터): meal
[저장 완료] id=TX-000004

$ python -m budget_app list --limit 3
TX-000004 | 2024-01-20 | expense | food         |        30000 | 저녁 #meal
TX-000003 | 2024-01-12 | expense | transport    |        20000 | 버스 #trip #bus
TX-000002 | 2024-01-05 | expense | rent         |       150000 | 기숙사비

$ python -m budget_app search --from 2024-01-10 --to 2024-01-31 --type expense --tag trip
TX-000003 | 2024-01-12 | expense | transport    |        20000 | 버스 #trip #bus

$ python -m budget_app budget set --month 2024-01 --amount 180000
[저장 완료] 2024-01 예산 180000원

$ python -m budget_app summary --month 2024-01 --top 3
총 수입: 300000원
총 지출: 200000원
잔액: 100000원
예산: 180000원 (사용률 111.1%)
[경고] 예산을 20000원 초과했습니다.

지출 TOP 3
1) rent 150000원
2) food 30000원
3) transport 20000원

$ python -m budget_app summary --month 2023-12
2023-12 데이터 없음

$ python -m budget_app category add snack
[저장 완료] category=snack

$ python -m budget_app category remove food
[오류] 사용 중인 카테고리입니다: food
[힌트] 거래를 옮기려면 category remove food --replace-with <카테고리>를 실행하세요.

$ python -m budget_app category remove food --replace-with snack
[삭제 완료] category=food

$ python -m budget_app category list
- transport
- rent
- salary
- etc
- snack

$ python -m budget_app update --id TX-000003 --amount 25000 --memo 고속버스
TX-000003 | 2024-01-12 | expense | transport    |        25000 | 고속버스 #trip #bus
[수정 완료] id=TX-000003

$ python -m budget_app delete --id TX-000004
[삭제 완료] id=TX-000004

$ python -m budget_app delete --id TX-000099
[오류] 없는 데이터입니다: TX-000099
[힌트] list 또는 search로 id를 확인하세요.

$ python -m budget_app export --out export.csv --month 2024-01
[완료] export.csv (3 records)

$ python -m budget_app backup
[완료] data/backups/20261223-062939-336267
```

정상 종료는 종료 코드 0, 오류는 1입니다. 오류가 나면 스택트레이스 대신 원인과 힌트를 출력합니다.

## 저장 파일

기본 위치는 실행한 폴더의 `data/`입니다. 폴더와 파일이 없으면 처음 실행할 때 만듭니다. 형식은 한 줄에 JSON 하나를 적는 JSONL이고 인코딩은 UTF-8입니다.

| 파일 | 한 줄의 예 |
| --- | --- |
| `transactions.jsonl` | `{"id": "TX-000003", "type": "expense", "date": "2024-01-12", "amount": 20000, "category": "transport", "memo": "버스", "tags": ["trip", "bus"]}` |
| `categories.jsonl` | `{"name": "food"}` |
| `budgets.jsonl` | `{"month": "2024-01", "amount": 180000}` |

- 카테고리 파일이 비어 있으면 food, transport, rent, salary, etc를 자동으로 만듭니다.
- `app.log`에는 실행한 명령, 성공 여부, 걸린 시간이 쌓입니다. `backups/`에는 백업이 들어갑니다.
- 거래 파일은 항상 날짜순으로 저장됩니다. 직접 고칠 때는 이 순서를 지켜야 합니다.

## 저장 형식으로 JSONL을 고른 이유

두 형식 모두 한 줄이 거래 한 건이라 한 줄씩 읽는 데는 차이가 없습니다.

| 비교 | JSONL | CSV |
| --- | --- | --- |
| 값의 타입 | 숫자, 문자열, 목록이 구분됩니다. | 모두 문자열이라 읽을 때마다 바꿔야 합니다. |
| 여러 개인 값(태그) | `["trip", "bus"]`처럼 그대로 담습니다. | 한 칸에 합쳤다가 다시 나눠야 합니다. |
| 메모 속 쉼표와 줄바꿈 | JSON이 알아서 처리하고, 한 건은 항상 한 줄입니다. | 따옴표 규칙이 필요하고, 한 건이 여러 줄이 될 수 있습니다. |
| 필드 추가(확장성) | 새 줄에만 필드를 더해도 예전 줄과 섞일 수 있습니다. | 첫 줄의 열 이름과 모든 줄을 맞춰야 합니다. |
| 사람이 읽고 고치기(편집성, 가독성) | 필드 이름이 줄마다 있어 뜻은 분명하지만 길고, 표로 열 수 없습니다. | 엑셀에서 표로 바로 열고 고칠 수 있습니다. |
| 파일 크기 | 필드 이름이 반복되어 더 큽니다. | 더 작습니다. |

프로그램이 읽고 쓰는 저장 파일은 타입과 태그가 정확히 남는 것이 중요해서 JSONL로 했습니다. 사람이 표로 다루는 일은 CSV가 편하므로 `import`와 `export`는 CSV를 씁니다.

## CSV 형식

가져오기와 내보내기가 같은 형식을 씁니다. UTF-8이고 첫 줄에 열 이름이 있어야 합니다.

| 열 | 필수 | 설명 |
| --- | --- | --- |
| `date` | Y | YYYY-MM-DD |
| `type` | Y | income 또는 expense |
| `category` | Y | 등록된 카테고리 |
| `amount` | Y | 양의 정수 |
| `memo` | N | 문자열 |
| `tags` | N | 쉼표로 구분한 문자열. 여러 개면 `"trip,bus"`처럼 따옴표로 감쌉니다. |

잘못된 줄은 이유를 출력하고 건너뛰며, 올바른 줄은 한 번에 저장합니다. 저장하다가 실패하면 원본이 그대로 남으므로 일부만 저장되는 일은 없습니다. 같은 파일을 두 번 가져오면 거래도 두 번 등록됩니다.

## 구조와 각 모듈의 책임

| 계층 | 파일 | 책임 | 모르는 것 |
| --- | --- | --- | --- |
| CLI | `cli.py` | 명령 해석, 입력 받기, 출력 | 파일 형식 |
| 서비스 | `service.py` | 검색, 요약, 카테고리 삭제 같은 규칙 | 화면 |
| 저장소 | `storage.py` | 파일 읽기와 쓰기 | 가계부 규칙 |
| 모델 | `models.py` | 거래의 모양과 값 검증 | 파일과 화면 |
| 공통 | `decorators.py`, `errors.py` | 오류 처리와 로그 | 각 명령의 내용 |

예를 들어 `delete --id TX-000004`는 다음 순서로 처리됩니다.

1. `cli.py`의 `cmd_delete`가 id를 읽어 `service.delete`를 부릅니다.
2. `service.py`가 그 id가 있는지 확인합니다. 없으면 `AppError`를 냅니다.
3. `storage.py`가 그 거래만 빼고 파일을 다시 씁니다.
4. `cli.py`가 "[삭제 완료]"를 출력합니다.

이렇게 나누면 저장 형식을 바꿀 때 `storage.py`만, 화면 문구를 바꿀 때 `cli.py`만 고치면 됩니다.

주요 클래스는 `Transaction`(거래, dataclass), `TransactionRepository`, `CategoryStore`, `BudgetStore`(파일 3개를 각각 담당), `BudgetService`(기능 모음)입니다.

## 제너레이터로 스트리밍하는 이유와 방식

`yield`를 쓴 함수는 값을 한꺼번에 돌려주지 않고, 요청받을 때마다 하나씩 만들어 내보냅니다. 그래서 파일이 커져도 메모리에는 지금 처리하는 부분만 있습니다.

`list --limit 3`은 다음 순서로 움직입니다.

1. `read_lines_reversed`가 파일의 끝에서부터 64KB씩 읽어 한 줄을 내보냅니다.
2. `parse_rows`와 `_parse`가 그 줄을 `Transaction`으로 바꿉니다.
3. `search`가 조건에 맞는 거래만 통과시킵니다.
4. `islice`가 3건을 받으면 멈춥니다. 파일의 나머지는 읽지 않습니다.

최신순으로 보여 주려면 보통 전체를 읽어 정렬해야 합니다. 이 프로그램은 저장할 때 날짜순을 유지하므로, 뒤에서부터 읽기만 하면 최신순이 됩니다. 대신 `add`도 파일을 다시 씁니다.

거래 20만 건(25MB) 파일로 잰 결과입니다.

| 방법 | 최대 메모리 | 시간 |
| --- | --- | --- |
| 전체를 리스트로 만든 뒤 10건 고르기 | 80.69MB | 805.0ms |
| 제너레이터로 10건만 읽기 (`list`) | 0.16MB | 0.1ms |
| 제너레이터로 전체를 훑어 합계 내기 (`summary`) | 0.25MB | 720.8ms |

`import`는 예외입니다. 날짜순으로 정렬해야 해서 가져올 CSV의 거래는 메모리에 모읍니다.

## 데코레이터로 분리한 것과 이유

데코레이터는 함수를 감싸서 앞뒤에 할 일을 더합니다.

| 데코레이터 | 붙인 곳 | 하는 일 |
| --- | --- | --- |
| `@handle_errors` | `main` | 오류를 원인과 힌트로 출력하고 종료 코드를 정합니다. |
| `@log_run` | 모든 `cmd_` 함수 | 성공 여부와 걸린 시간을 `app.log`에 남깁니다. |

없으면 14개 명령마다 같은 `try`와 시간 측정 코드를 넣어야 합니다. 분리해 두면 명령 함수에는 그 명령이 할 일만 남고, 로그 형식을 바꿀 때 한 곳만 고칩니다.

## 타입 힌트로 얻은 이점

- **약속이 보입니다.** `def newest_first(self) -> Iterator[Transaction]`만 보고도 거래를 한 건씩 받는다는 것을 압니다.
- **빠뜨린 경우를 찾습니다.** `rewrite`가 받는 함수의 타입은 `Callable[[Transaction], Transaction | None]`입니다. `None`이 삭제를 뜻한다는 것이 타입에 드러나고, 이를 처리하지 않으면 검사 도구가 알려 줍니다.
- **검증이 끝났는지 구분됩니다.** `parse_amount(text: str) -> int`를 지난 금액은 `int`이므로, 문자열을 그대로 저장하는 실수를 막습니다.

`mypy --strict` 검사를 통과했습니다. mypy는 개발할 때만 쓴 도구이고 실행에는 필요 없습니다.

## 파일을 안전하게 저장하는 방법

수정과 삭제는 원본에 바로 쓰지 않습니다(`storage.py`의 `atomic_writer`).

1. 같은 폴더의 임시 파일에 전체 내용을 씁니다.
2. `os.fsync`로 디스크에 기록될 때까지 기다립니다.
3. `os.replace`로 원본과 한 번에 바꿉니다.

도중에 프로그램이 꺼져도 원본은 그대로입니다. 저장 파일에 깨진 줄이 있으면 고쳐 쓰지 않고 오류를 냅니다.

## 한계

- 거래가 늘면 저장이 느려집니다. 10만 건에서 `list`는 0.2ms지만 `add`는 약 0.9초가 걸립니다. `add`, `update`, `delete`가 파일 전체를 다시 쓰기 때문입니다. 더 커지면 월별로 파일을 나누거나, 필요한 부분만 고칠 수 있는 SQLite로 바꾸는 방법이 있습니다.
- 두 터미널에서 동시에 저장하면 한쪽 변경이 사라질 수 있습니다. 혼자 쓰는 프로그램이라 잠금은 넣지 않았습니다.
- 번호가 가장 큰 거래를 지우면 다음 거래가 그 번호를 다시 씁니다.
