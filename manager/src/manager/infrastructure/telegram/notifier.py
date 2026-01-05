from aiogram import Bot
from aiogram.exceptions import AiogramError, TelegramBadRequest, TelegramNotFound
from logs import get_logger

from manager.application import errors
from manager.infrastructure.telegram.retry import build_telegram_retry

logger = get_logger()


class TelegramNotifier:
    def __init__(
        self,
        bot: Bot,
        timeout_seconds: float = 30.0,
        retry_max_time_seconds: float = 300.0,
        retry_max_tries: int = 10,
    ) -> None:
        self._bot = bot
        self._timeout_seconds = timeout_seconds
        self._retry = build_telegram_retry(
            max_time_seconds=retry_max_time_seconds,
            max_tries=retry_max_tries,
        )

    async def send_message(self, chat_id: int, message: str) -> None:
        try:
            await self._send_with_retry(chat_id=chat_id, message=message)
        except (TelegramBadRequest, TelegramNotFound) as exc:
            raise errors.NotFoundError.from_id(chat_id) from exc
        except AiogramError as exc:
            logger.exception(
                "Telegram notify failed",
                chat_id=chat_id,
            )
            raise errors.TelegramNotifyError("Telegram notify failed") from exc

    async def _send_with_retry(self, chat_id: int, message: str) -> None:
        @self._retry
        async def _send() -> None:
            await self._bot.send_message(
                chat_id=chat_id,
                text=message,
                request_timeout=int(self._timeout_seconds),
            )

        await _send()
