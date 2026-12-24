# Mission 2-1 · 나만의 용돈 기입장

터미널에서 수입과 지출을 기록하고, 찾고, 월별로 요약하는 Python 프로그램입니다. 값을 잘못 넣거나 저장하는 도중에 꺼져도 기록이 깨지지 않게 만드는 데 중점을 두었습니다.

## 한눈에 보기

| 항목 | 내용 |
| --- | --- |
| 만든 것 | 명령 14개로 쓰는 터미널 가계부 |
| 사용 기술 | Python 표준 라이브러리만 사용. 따로 설치할 것이 없습니다. |
| 확인한 환경 | Python 3.11, 3.13 (과제 조건은 3.10 이상) |
| 필수 요구사항 | 기능 10가지와 규칙, 제약을 모두 충족 |
| 보너스 과제 | 4개 중 3개 완료. 반복 내역 자동 생성은 만들지 않았습니다. |
| 자동 시험 | 14개 모두 통과 |

## 둘러보는 순서

위에서부터 차례로 보면 프로그램 전체가 이어집니다. 링크를 누르면 실제 실행 결과나 자세한 설명이 나옵니다.

| # | 볼 것 | 핵심 |
| --- | --- | --- |
| 1 | [거래 추가](#3-거래-추가-add) | 날짜, 타입, 카테고리, 금액을 하나씩 묻습니다. 틀려도 꺼지지 않고, 이유를 알려 준 뒤 그 항목만 다시 묻습니다. |
| 2 | [목록](#4-목록-list)과 [검색](#5-검색-search) | 최신 거래부터 보여 줍니다. 목록은 파일 끝에서부터 필요한 건수만 읽고 멈춥니다. |
| 3 | [예산과 월별 요약](#6-예산과-월별-요약-budget-summary) | 한 달 수입, 지출, 잔액을 계산하고 예산을 넘으면 사용률과 초과 금액으로 경고합니다. |
| 4 | [카테고리 삭제](#7-카테고리-관리-category) | 거래가 쓰고 있는 카테고리는 지우지 않습니다. 옮길 카테고리를 함께 적어야 지웁니다. |
| 5 | [저장 파일](#저장-파일) | 거래, 카테고리, 예산을 파일 3개에 나눠 저장하므로 프로그램을 꺼도 기록이 남습니다. |
| 6 | [모듈 구조](#구조와-각-모듈의-책임) | 화면, 규칙, 파일, 데이터 모양을 나눴습니다. 파일을 읽고 쓰는 코드는 `storage.py`에 모았습니다. |
| 7 | [안전한 저장](#파일을-안전하게-저장하는-방법) | 새 내용을 임시 파일에 모두 쓴 뒤 원본과 한 번에 바꿉니다. 도중에 꺼져도 원본이 남습니다. |

### 짧은 시연

저장 폴더가 빈 처음 상태에서 실행하는 명령 5개입니다. 첫 명령에서 날짜로 `2024-13-40`을 넣으면 다시 묻습니다. 그다음 `2024-01-20`, `expense`, `food`, `15000`, `점심`, `meal`을 차례로 넣습니다.

```bash
python -m budget_app add
python -m budget_app budget set --month 2024-01 --amount 10000
python -m budget_app summary --month 2024-01
python -m budget_app category remove food
python -m budget_app delete --id TX-000099
```

요약에는 `[경고] 예산을 5000원 초과했습니다.`가 나옵니다. 마지막 두 명령은 사용 중인 카테고리와 없는 id를 오류와 힌트로 막습니다.

## 요구사항 달성표

과제에 적힌 요구사항을 순서대로 옮기고, 실제 출력과 확인할 곳을 붙였습니다. O는 충족, △는 일부 충족, X는 하지 않은 것입니다.

### 기능 10가지

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 거래 추가 `add`: 대화형 입력, 저장 메시지와 id | O | `[저장 완료] id=TX-000004` | [기록](#3-거래-추가-add), [코드](budget_app/cli.py#L55-L65) |
| 거래 목록 `list`: 최신순, `--limit` | O | `--limit 3`을 주면 최신 3건만 출력 | [기록](#4-목록-list), [코드](budget_app/cli.py#L68-L71) |
| 거래 검색 `search`: 기간, 카테고리, 타입, 메모, 태그 | O | 조건 4개에 맞는 `TX-000003` 한 건만 출력. 최신순은 시험으로 확인 | [기록](#5-검색-search), [시험](tests/test_budget_app.py#L68-L75), [코드](budget_app/service.py#L36-L45) |
| 월별 요약 `summary`: 수입, 지출, 잔액, TOP N | O | `총 지출: 200000원`, `잔액: 100000원`, `1) rent 150000원` | [기록](#6-예산과-월별-요약-budget-summary), [코드](budget_app/service.py#L123-L133) |
| 데이터가 없는 달은 "데이터 없음" 출력 | O | `2023-12 데이터 없음` | [기록](#6-예산과-월별-요약-budget-summary), [코드](budget_app/cli.py#L85-L86) |
| 예산 `budget`: 저장, 사용률, 초과 경고 | O | `예산: 180000원 (사용률 111.1%)`, `[경고] 예산을 20000원 초과했습니다.` | [기록](#6-예산과-월별-요약-budget-summary), [코드](budget_app/cli.py#L89-L92) |
| 카테고리 `category`: 추가, 목록, 삭제, 사용 중 처리 | O | `[오류] 사용 중인 카테고리입니다: food` | [기록](#7-카테고리-관리-category), [코드](budget_app/service.py#L143-L161) |
| 거래 수정 `update`: id로 수정, 없는 id 처리 | O | `[수정 완료] id=TX-000003`, `[오류] 없는 데이터입니다: TX-000099` | [기록](#8-거래-수정-update), [코드](budget_app/service.py#L110-L115) |
| 거래 삭제 `delete`: id로 삭제, 없는 id 처리 | O | `[삭제 완료] id=TX-000004`, 없는 id는 오류 | [기록](#9-거래-삭제-delete), [코드](budget_app/service.py#L117-L119) |
| 가져오기 `import`: CSV 일괄 등록, 처리 건수 | O | `[완료] imported=3, skipped=1` | [기록](#2-csv-가져오기-import), [코드](budget_app/service.py#L165-L186) |
| 내보내기 `export`: 기간 조건 필수, 처리 건수 | O | `[완료] export.csv (3 records)`, 기간이 없으면 `[오류] 내보낼 기간이 없습니다.` | [기록](#10-csv-내보내기-export), [코드](budget_app/cli.py#L159-L164) |

### 입력, 저장, 구조

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 저장 파일 3개 이상으로 영구 저장 | O | `transactions.jsonl`, `categories.jsonl`, `budgets.jsonl` | [기록](#12-저장된-파일과-로그), [설명](#저장-파일) |
| 저장 폴더 기본값 `./data`, 옵션으로 변경 | O | `--data-dir other`로 실행하면 `other` 폴더에 저장 | [기록](#13-도움말과-저장-폴더-변경) |
| 처음 실행할 때 파일 자동 생성, 기본 카테고리 생성(안 A) | O | 첫 실행 뒤 `{"name": "food"}` 등 5개가 생김 | [기록](#1-처음-실행), [코드](budget_app/storage.py#L145-L149) |
| 모든 명령에 `--help`, 옵션 표기는 `--` | O | `--month YYYY-MM      요약할 달` | [기록](#13-도움말과-저장-폴더-변경), [명령 표](#명령) |
| `update`의 입력 방식을 하나로 고정 | O | 옵션 방식(안 A)으로 고정 | [명령 표](#명령), [코드](budget_app/cli.py#L241-L248) |
| 거래 필드 7개, dataclass, 클래스 2개 이상 | O | `Transaction` 등 주요 클래스 5개 | [코드](budget_app/models.py#L12-L23), [설명](#구조와-각-모듈의-책임) |
| 날짜, 금액, 타입, 카테고리 검증 | O | 네 가지 모두 이유를 알려 주고 다시 물음 | [기록](#3-거래-추가-add), [코드](budget_app/models.py#L35-L72), [카테고리 검사](budget_app/service.py#L81-L90) |
| 목록과 검색을 제너레이터로 스트리밍 | O | 거래 20만 건 파일에서 `list`의 최대 메모리 `0.16MB` | [설명](#제너레이터로-스트리밍하는-이유와-방식), [코드](budget_app/storage.py#L47-L59) |
| 수정, 삭제할 때 안정적으로 저장 | O | 임시 파일에 쓰고 `os.replace`로 교체 | [설명](#파일을-안전하게-저장하는-방법), [코드](budget_app/storage.py#L21-L38) |
| 공통 기능 데코레이터 1개 이상 | O | `@handle_errors`, `@log_run` 두 개. 로그에 `cmd_export 성공`이 남음 | [설명](#데코레이터로-분리한-것과-이유), [기록](#12-저장된-파일과-로그), [코드](budget_app/decorators.py#L20-L63) |
| 오류는 원인과 힌트로 출력, 종료 코드 구분 | O | 정상은 0, 오류는 1. 명령과 입력의 오류는 스택트레이스 없이 안내함(저장 파일을 손으로 고친 경우는 제외) | [기록](#9-거래-삭제-delete), [코드](budget_app/decorators.py#L29-L45) |
| 모듈 3개 이상으로 분리 | O | 모듈 6개 (`cli`, `service`, `storage`, `models`, `decorators`, `errors`) | [설명](#구조와-각-모듈의-책임) |
| README에 실행 방법, 저장 위치와 형식, 명령 예시, CSV 스키마 | O | 네 가지 모두 이 문서에 있음 | [실행](#실행-방법), [저장](#저장-파일), [예시](#실행-기록), [CSV](#csv-형식) |

### 제약 사항과 보너스 과제

| 요구사항 | 달성 | 실제 결과 | 확인할 곳 |
| --- | --- | --- | --- |
| 제약: Python 3.10 이상, 표준 라이브러리만 사용 | O | 3.11과 3.13에서 시험 통과, 설치하는 패키지 없음 | [기록](#14-자동-시험) |
| 제약: JSONL과 CSV 중 저장 형식 하나 선택 | O | JSONL. CSV는 가져오기와 내보내기에만 사용 | [이유](#저장-형식으로-jsonl을-고른-이유) |
| 보너스: 백업 | O | `[완료] data/backups/20261224-045638-205637` | [기록](#11-백업-backup), [코드](budget_app/service.py#L212-L218) |
| 보너스: 반복 내역 자동 생성 | X | 월급이나 월세를 매달 자동으로 넣는 기능은 없음 | |
| 보너스: 출력 정렬 | O | 한글 폭까지 계산해 칸을 맞춤 | [기록](#4-목록-list), [코드](budget_app/cli.py#L34-L49) |
| 보너스: 저장 원자성 강화 | O | 쓰는 도중 오류가 나도 원본이 그대로인지 시험함 | [설명](#파일을-안전하게-저장하는-방법), [시험](tests/test_budget_app.py#L144-L150) |

## 과제 목표별 설명

| 과제 목표 | 한 문장 답 | 자세히 |
| --- | --- | --- |
| 파일에 영구 저장하고 추가, 조회, 수정, 삭제, 검색, 요약을 구현한다 | 거래 한 건을 JSON 한 줄로 적는 파일에 저장하고, 명령마다 그 파일을 읽거나 새로 씁니다. | [저장 파일](#저장-파일), [실행 기록](#실행-기록) |
| 모델, 저장소, 서비스, CLI의 책임을 설명한다 | 모델은 데이터 모양, 저장소는 파일, 서비스는 규칙, CLI는 화면만 맡습니다. | [구조와 각 모듈의 책임](#구조와-각-모듈의-책임) |
| 제너레이터로 스트리밍하는 이유와 방식을 설명한다 | 요청받을 때마다 한 건씩 만들기 때문에 파일이 커져도 메모리는 거의 늘지 않습니다. | [제너레이터](#제너레이터로-스트리밍하는-이유와-방식) |
| 데코레이터로 공통 기능을 분리한 이유를 설명한다 | 오류 처리와 로그를 14개 명령에 되풀이하지 않고 한 곳에만 적습니다. | [데코레이터](#데코레이터로-분리한-것과-이유) |
| 타입 힌트의 이점을 실제 코드로 설명한다 | 함수가 무엇을 받고 돌려주는지 보이고, 빠뜨린 경우를 실행 전에 찾습니다. | [타입 힌트](#타입-힌트로-얻은-이점) |

## 자주 묻는 질문

### 최신순으로 보여 주는데 왜 조회할 때는 정렬하지 않나요?

저장할 때 이미 날짜순으로 넣어 두기 때문입니다. 새 거래도 알맞은 날짜 자리에 끼워 넣으므로, 파일을 끝에서부터 읽기만 하면 최신순이 됩니다. ([코드](budget_app/storage.py#L116-L123))

### 저장하는 도중에 컴퓨터가 꺼지면 기록이 사라지나요?

원본은 그대로 남습니다. 임시 파일에 전체를 쓴 다음 마지막에 이름만 바꾸므로, 원본은 바뀌기 전이거나 완전히 바뀐 뒤, 둘 중 하나입니다. 반쯤 쓰인 상태는 생기지 않습니다. ([설명](#파일을-안전하게-저장하는-방법))

### 잘못된 값은 어디에서 걸러지나요?

형식은 `models.py`의 `parse_` 함수가, 등록된 카테고리인지는 `service.py`의 `check_category`가 확인합니다. 대화형 입력, 명령 옵션, CSV 가져오기가 모두 같은 함수를 거칩니다. ([코드](budget_app/models.py#L31-L83), [카테고리 검사](budget_app/service.py#L81-L90))

### 사용 중인 카테고리를 왜 바로 지우지 않나요?

지우면 목록에 없는 카테고리를 쓰는 거래가 남기 때문입니다. `--replace-with`로 옮길 곳을 받으면 거래를 먼저 옮기고 카테고리를 나중에 지웁니다. 그 사이에 꺼져도 주인 없는 거래가 생기지 않습니다. ([코드](budget_app/service.py#L143-L161))

### 저장은 JSONL인데 가져오기와 내보내기는 왜 CSV인가요?

프로그램이 쓰는 파일은 숫자와 태그 목록이 정확히 남아야 해서 JSONL이 맞고, 사람이 표로 열어 고치는 파일은 CSV가 편합니다. 내보낸 파일에는 BOM(인코딩을 알리는 표시)이 없어, 엑셀에서는 `데이터`의 `텍스트/CSV에서`로 UTF-8을 골라 열어야 한글이 깨지지 않습니다. ([비교표](#저장-형식으로-jsonl을-고른-이유))

### 거래가 아주 많아지면 무엇이 먼저 느려지나요?

저장이 먼저 느려집니다. 10만 건에서 `list`는 0.2ms지만 `add`는 약 0.9초가 걸립니다. 저장할 때마다 파일 전체를 다시 쓰기 때문이며, 더 커지면 월별로 파일을 나누거나 SQLite로 바꿉니다. ([한계](#한계))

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

`--data-dir <폴더>`는 모든 명령에서 쓸 수 있습니다. 메모나 태그를 지우려면 `update --id <id> --memo=""`처럼 `=` 뒤에 빈 값을 넣습니다.

## 실행 기록

2026-12-24에 Ubuntu 24.04, Python 3.13.18에서 빈 폴더부터 차례로 실행한 결과입니다. `$`로 시작하는 줄이 입력한 명령이고 나머지가 출력입니다.

### 1. 처음 실행

저장 파일이 없으면 자동으로 만들고, 기본 카테고리 5개를 넣습니다.

```text
$ python -m budget_app list
거래가 없습니다.
$ ls -1 data
app.log
budgets.jsonl
categories.jsonl
transactions.jsonl
$ cat data/categories.jsonl
{"name": "food"}
{"name": "transport"}
{"name": "rent"}
{"name": "salary"}
{"name": "etc"}
```

### 2. CSV 가져오기 (import)

올바른 줄 3개는 저장하고, 날짜가 잘못된 줄 1개는 이유를 알려 주고 건너뜁니다.

```text
$ cat import.csv
date,type,category,amount,memo,tags
2024-01-01,income,salary,300000,용돈,
2024-01-05,expense,rent,150000,기숙사비,
2024-01-12,expense,transport,20000,버스,"trip,bus"
2024-13-40,expense,food,5000,날짜가 잘못된 줄,
$ python -m budget_app import --from import.csv
[건너뜀] 5번째 줄: 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[완료] imported=3, skipped=1
```

### 3. 거래 추가 (add)

날짜, 타입, 카테고리, 금액에 일부러 틀린 값을 한 번씩 넣었습니다. 그때마다 이유와 힌트가 나오고 같은 항목을 다시 묻습니다.

```text
$ python -m budget_app add
날짜(YYYY-MM-DD): 2024-13-40
[오류] 날짜 형식이 올바르지 않습니다 (YYYY-MM-DD).
[힌트] 예: 2024-01-15
날짜(YYYY-MM-DD): 2024-01-20
타입(income/expense): gift
[오류] 타입은 income 또는 expense여야 합니다.
[힌트] 수입은 income, 지출은 expense를 입력하세요.
타입(income/expense): expense
카테고리(food, transport, rent, salary, etc): none
[오류] 등록되지 않은 카테고리입니다: none
[힌트] 등록된 카테고리: food, transport, rent, salary, etc. 새로 만들려면 category add를 실행하세요.
카테고리(food, transport, rent, salary, etc): food
금액(양수): 0
[오류] 금액은 0보다 큰 정수여야 합니다 (최대 15자리).
[힌트] 쉼표 없이 숫자만 입력하세요. 예: 15000
금액(양수): 30000
메모(선택): 저녁
태그(쉼표로 구분, 없으면 엔터): meal
[저장 완료] id=TX-000004
```

### 4. 목록 (list)

```text
$ python -m budget_app list --limit 3
TX-000004 | 2024-01-20 | expense | food         |        30000 | 저녁 #meal
TX-000003 | 2024-01-12 | expense | transport    |        20000 | 버스 #trip #bus
TX-000002 | 2024-01-05 | expense | rent         |       150000 | 기숙사비
```

### 5. 검색 (search)

```text
$ python -m budget_app search --from 2024-01-10 --to 2024-01-31 --type expense --tag trip
TX-000003 | 2024-01-12 | expense | transport    |        20000 | 버스 #trip #bus
$ python -m budget_app search --category rent --q 기숙사
TX-000002 | 2024-01-05 | expense | rent         |       150000 | 기숙사비
```

### 6. 예산과 월별 요약 (budget, summary)

```text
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
```

### 7. 카테고리 관리 (category)

`food`는 거래가 쓰고 있어 그냥 지우면 막히고, 옮길 카테고리를 적으면 지워집니다.

```text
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
```

### 8. 거래 수정 (update)

```text
$ python -m budget_app update --id TX-000003 --amount 25000 --memo 고속버스
TX-000003 | 2024-01-12 | expense | transport    |        25000 | 고속버스 #trip #bus
[수정 완료] id=TX-000003
$ python -m budget_app update --id TX-000099 --amount 1
[오류] 없는 데이터입니다: TX-000099
[힌트] list 또는 search로 id를 확인하세요.
$ echo $?
1
```

### 9. 거래 삭제 (delete)

macOS와 Linux에서 `echo $?`는 바로 앞 명령의 종료 코드를 보여 줍니다(PowerShell은 `echo $LASTEXITCODE`). 정상이면 0, 오류면 1입니다. 오류가 나면 스택트레이스 대신 원인과 힌트를 출력합니다.

```text
$ python -m budget_app delete --id TX-000004
[삭제 완료] id=TX-000004
$ echo $?
0
$ python -m budget_app delete --id TX-000099
[오류] 없는 데이터입니다: TX-000099
[힌트] list 또는 search로 id를 확인하세요.
$ echo $?
1
```

### 10. CSV 내보내기 (export)

```text
$ python -m budget_app export --out export.csv --month 2024-01
[완료] export.csv (3 records)
$ cat export.csv
date,type,category,amount,memo,tags
2024-01-01,income,salary,300000,용돈,
2024-01-05,expense,rent,150000,기숙사비,
2024-01-12,expense,transport,25000,고속버스,"trip,bus"
$ python -m budget_app export --out export.csv
[오류] 내보낼 기간이 없습니다.
[힌트] --month YYYY-MM 또는 --from, --to를 입력하세요.
```

### 11. 백업 (backup)

```text
$ python -m budget_app backup
[완료] data/backups/20261224-045638-205637
$ ls -1 data/backups/*
budgets.jsonl
categories.jsonl
transactions.jsonl
```

### 12. 저장된 파일과 로그

앞에서 수정한 금액과 삭제한 거래가 파일에 그대로 반영되어 있습니다. 로그에는 명령, 성공 여부, 걸린 시간이 쌓입니다.

```text
$ cat data/transactions.jsonl
{"id": "TX-000001", "type": "income", "date": "2024-01-01", "amount": 300000, "category": "salary", "memo": "용돈", "tags": []}
{"id": "TX-000002", "type": "expense", "date": "2024-01-05", "amount": 150000, "category": "rent", "memo": "기숙사비", "tags": []}
{"id": "TX-000003", "type": "expense", "date": "2024-01-12", "amount": 25000, "category": "transport", "memo": "고속버스", "tags": ["trip", "bus"]}
$ cat data/budgets.jsonl
{"month": "2024-01", "amount": 180000}
$ tail -n 5 data/app.log
2026-12-24 04:56:37,114 cmd_delete 성공 1.0ms
2026-12-24 04:56:37,416 cmd_delete 실패 0.1ms
2026-12-24 04:56:37,719 cmd_export 성공 1.1ms
2026-12-24 04:56:38,023 cmd_export 실패 0.0ms
2026-12-24 04:56:38,206 cmd_backup 성공 0.4ms
```

### 13. 도움말과 저장 폴더 변경

```text
$ python -m budget_app summary --help
usage: python -m budget_app summary [-h] [--data-dir DATA_DIR] --month YYYY-MM [--top N]

월별 요약

options:
  -h, --help           show this help message and exit
  --data-dir DATA_DIR  저장 폴더 (기본: ./data)
  --month YYYY-MM      요약할 달
  --top N              지출이 큰 카테고리 수 (기본: 3)
$ python -m budget_app --data-dir other list
거래가 없습니다.
$ ls -1 other
app.log
budgets.jsonl
categories.jsonl
transactions.jsonl
```

### 14. 자동 시험

기능, 입력 검증, 깨진 파일, 저장 실패까지 14개를 확인합니다. Python 3.11에서도 모두 통과합니다.

```text
$ python -m unittest
..............
----------------------------------------------------------------------
Ran 14 tests in 0.171s

OK
$ python --version
Python 3.13.18
```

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

두 형식 모두 보통 한 줄이 거래 한 건이라 한 줄씩 읽을 수 있습니다. 차이는 아래와 같습니다.

| 비교 | JSONL | CSV |
| --- | --- | --- |
| 값의 타입 | 숫자, 문자열, 목록이 구분됩니다. | 모두 문자열이라 읽을 때마다 바꿔야 합니다. |
| 여러 개인 값(태그) | `["trip", "bus"]`처럼 그대로 담습니다. | 한 칸에 합쳤다가 다시 나눠야 합니다. |
| 메모 속 쉼표와 줄바꿈 | JSON이 알아서 처리하고, 한 건은 항상 한 줄입니다. | 따옴표 규칙이 필요하고, 한 건이 여러 줄이 될 수 있습니다. |
| 필드 추가(확장성) | 새 줄에만 필드를 더해도 예전 줄과 섞일 수 있습니다. | 첫 줄의 열 이름과 모든 줄을 맞춰야 합니다. |
| 사람이 읽고 고치기(편집성, 가독성) | 필드 이름이 줄마다 있어 뜻은 분명하지만 길고, 표로 열 수 없습니다. | 엑셀에서 표로 열고 고칠 수 있습니다. 한글은 UTF-8을 골라 열어야 합니다. |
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
| 저장소 | `storage.py` | 파일 읽기와 쓰기 | 검색, 요약, 삭제 규칙 |
| 모델 | `models.py` | 거래의 모양과 값 검증 | 파일과 화면 |
| 공통 | `decorators.py`, `errors.py` | 오류 처리와 로그 | 각 명령의 내용 |

예를 들어 `delete --id TX-000004`는 다음 순서로 처리됩니다.

1. `cli.py`의 `cmd_delete`가 id를 읽어 `service.delete`를 부릅니다.
2. `service.py`가 그 id가 있는지 확인합니다. 없으면 `AppError`를 냅니다.
3. `storage.py`가 그 거래만 빼고 파일을 다시 씁니다.
4. `cli.py`가 "[삭제 완료]"를 출력합니다.

이렇게 나누면 저장 방식을 바꿀 때는 `storage.py`와 `service.py`의 파일 이름 3줄을, 화면 문구를 바꿀 때는 `cli.py`와 오류 문구가 있는 `models.py`, `service.py`, `decorators.py`를 고칩니다.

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
