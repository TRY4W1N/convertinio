from typing import BinaryIO

from aiogram import Bot
from aiogram.exceptions import AiogramError, TelegramBadRequest, TelegramNotFound
from aiogram.types import BufferedInputFile
from structlog import get_logger

from manager.application import errors

logger = get_logger()


class TelegramFileStorage:
    def __init__(self, bot: Bot, timeout_seconds: float = 30.0) -> None:
        self._bot = bot
        self._timeout_seconds = timeout_seconds

    async def download(self, file_id: str) -> bytes:
        try:
            file_obj = await self._bot.download(
                file_id, timeout=int(self._timeout_seconds)
            )
        except (TelegramBadRequest, TelegramNotFound) as exc:
            raise errors.NotFoundError.from_id(file_id) from exc
        except AiogramError as exc:
            logger.exception("Telegram file download failed", extra={"file_id": file_id})
            raise errors.TelegramFileError("Telegram file download failed") from exc

        if file_obj is None:
            raise errors.TelegramFileError("Telegram file download returned empty file")

        return self._read_content(file_obj)

    async def upload(
        self,
        chat_id: int,
        filename: str,
        content: bytes,
        message: str | None = None,
    ) -> str:
        try:
            response = await self._bot.send_document(
                chat_id=chat_id,
                document=BufferedInputFile(content, filename=filename),
                caption=message,
                request_timeout=int(self._timeout_seconds),
            )
        except (TelegramBadRequest, TelegramNotFound) as exc:
            raise errors.NotFoundError.from_id(chat_id) from exc
        except AiogramError as exc:
            logger.exception("Telegram file upload failed", extra={"chat_id": chat_id})
            raise errors.TelegramFileError("Telegram file upload failed") from exc

        document = response.document
        if document is None or not document.file_id:
            raise errors.TelegramFileError("Telegram file upload returned empty file_id")

        return document.file_id

    def _read_content(self, file_obj: BinaryIO) -> bytes:
        if hasattr(file_obj, "getvalue"):
            data = file_obj.getvalue()
        else:
            data = file_obj.read()
        if not isinstance(data, (bytes, bytearray)):
            raise errors.TelegramFileError(
                "Telegram file download returned invalid data"
            )
        return bytes(data)
