from collections.abc import Awaitable, Callable
from typing import TypeVar

import backoff
from aiogram.exceptions import AiogramError, TelegramBadRequest, TelegramNotFound
from backoff._typing import Details
from logs import get_logger

logger = get_logger()

T = TypeVar("T")


def build_telegram_retry(
    max_time_seconds: float,
    max_tries: int,
) -> Callable[[Callable[..., Awaitable[T]]], Callable[..., Awaitable[T]]]:
    return backoff.on_exception(
        backoff.expo,
        AiogramError,
        max_time=max_time_seconds,
        max_tries=max_tries,
        jitter=backoff.full_jitter,
        giveup=_is_giveup_error,
        on_backoff=_log_backoff,
        on_success=_log_success,
        on_giveup=_log_giveup,
    )


def _is_giveup_error(exc: BaseException) -> bool:
    return isinstance(exc, (TelegramBadRequest, TelegramNotFound))


def _log_backoff(details: Details) -> None:
    exception = details.get("exception")
    if exception:
        logger.exception(
            "Telegram retry attempt failed",
            tries=details.get("tries"),
            elapsed=details.get("elapsed"),
            wait=details.get("wait"),
            exc_info=exception,
        )
        return
    logger.debug(
        "Telegram retry attempt failed",
        tries=details.get("tries"),
        elapsed=details.get("elapsed"),
        wait=details.get("wait"),
    )


def _log_success(details: Details) -> None:
    logger.debug(
        "Telegram retry attempt succeeded",
        tries=details.get("tries"),
        elapsed=details.get("elapsed"),
    )


def _log_giveup(details: Details) -> None:
    exception = details.get("exception")
    if exception:
        logger.exception(
            "Telegram retry giveup",
            tries=details.get("tries"),
            elapsed=details.get("elapsed"),
            exc_info=exception,
        )
        return
    logger.debug(
        "Telegram retry giveup",
        tries=details.get("tries"),
        elapsed=details.get("elapsed"),
    )
