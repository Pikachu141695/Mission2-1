"""python -m budget_app 으로 실행할 때 가장 먼저 실행되는 파일."""

import sys

from .cli import main

# main이 돌려준 숫자가 프로그램의 종료 코드가 된다. 0은 정상, 나머지는 오류다.
sys.exit(main())
