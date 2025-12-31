import logging

from aiogram import Bot
from aiogram.exceptions import AiogramError, TelegramBadRequest, TelegramNotFound
from structlog import get_logger

from manager.application import errors

logger: logging.Logger = get_logger()


class TelegramNotifier:
    def __init__(self, bot: Bot, timeout_seconds: float = 30.0) -> None:
        self._bot = bot
        self._timeout_seconds = timeout_seconds

    async def send_message(self, chat_id: int, message: str) -> None:
        try:
            await self._bot.send_message(
                chat_id=chat_id,
                text=message,
                request_timeout=int(self._timeout_seconds),
            )
        except (TelegramBadRequest, TelegramNotFound) as exc:
            raise errors.NotFoundError.from_id(chat_id) from exc
        except AiogramError as exc:
            logger.exception(
                "Telegram notify failed",
                extra={"chat_id": chat_id},
            )
            raise errors.TelegramNotifyError("Telegram notify failed") from exc
