"""데코레이터: 여러 명령에 공통으로 필요한 일을 함수 바깥으로 분리한다."""

import functools
import logging
import os
import sys
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from .errors import AppError

# P는 원래 함수의 인자, R은 반환값의 타입이다. 감싼 뒤에도 타입 정보가 유지된다.
P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger("budget_app")


def handle_errors(func: Callable[P, None]) -> Callable[P, int]:
    """오류를 원인과 힌트로 바꿔 출력하고, 종료 코드를 돌려준다."""

    @functools.wraps(func)  # 감싼 함수의 이름과 설명을 원래 함수와 같게 한다.
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> int:
        try:
            func(*args, **kwargs)
            sys.stdout.flush()
            return 0
        except AppError as error:
            return fail(error.message, error.hint)
        except (KeyboardInterrupt, EOFError):
            return fail("입력이 중단되었습니다.", "저장하지 않았습니다. 명령을 다시 실행하세요.")
        except BrokenPipeError:
            # list | head처럼 받는 쪽이 먼저 끝난 경우라 조용히 끝낸다.
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            return 1
        except OSError as error:
            return fail(f"파일을 처리하지 못했습니다: {error.filename} ({error.strerror})", "경로와 권한을 확인하세요.")

    return wrapper


def fail(message: str, hint: str) -> int:
    print(f"[오류] {message}\n[힌트] {hint}", file=sys.stderr)
    return 1


def log_run(func: Callable[P, R]) -> Callable[P, R]:
    """실행 결과와 걸린 시간을 로그에 남긴다. 오류는 기록만 하고 다시 던진다."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = "실패"
        try:
            value = func(*args, **kwargs)
            result = "성공"
            return value
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            logger.info("%s %s %.1fms", func.__name__, result, elapsed)

    return wrapper
