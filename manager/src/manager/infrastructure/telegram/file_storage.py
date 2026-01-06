from typing import BinaryIO

from aiogram import Bot
from aiogram.exceptions import AiogramError, TelegramBadRequest, TelegramNotFound
from aiogram.types import BufferedInputFile, Message
from logs import get_logger

from manager.application import errors
from manager.infrastructure.telegram.retry import build_telegram_retry

logger = get_logger()


class TelegramFileStorage:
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

    async def download(self, file_id: str) -> bytes:
        try:
            file_obj = await self._download_with_retry(file_id=file_id)
        except TelegramBadRequest as exc:
            if self._is_file_too_big(exc):
                raise errors.TelegramFileTooLargeError(
                    "Telegram file is too big for download"
                ) from exc
            raise errors.NotFoundError.from_id(file_id) from exc
        except TelegramNotFound as exc:
            raise errors.NotFoundError.from_id(file_id) from exc
        except AiogramError as exc:
            logger.exception("Telegram file download failed", file_id=file_id)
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
            response = await self._upload_with_retry(
                chat_id=chat_id,
                filename=filename,
                content=content,
                message=message,
            )
        except (TelegramBadRequest, TelegramNotFound) as exc:
            raise errors.NotFoundError.from_id(chat_id) from exc
        except AiogramError as exc:
            logger.exception("Telegram file upload failed", chat_id=chat_id)
            raise errors.TelegramFileError("Telegram file upload failed") from exc

        file_id: str | None = None
        if response.document and response.document.file_id:
            file_id = response.document.file_id
        elif response.video and response.video.file_id:
            file_id = response.video.file_id
        elif response.animation and response.animation.file_id:
            file_id = response.animation.file_id

        if not file_id:
            raise errors.TelegramFileError("Telegram file upload returned empty file_id")

        return file_id

    async def _download_with_retry(self, file_id: str) -> BinaryIO | None:
        @self._retry
        async def _download() -> BinaryIO | None:
            return await self._bot.download(file_id, timeout=int(self._timeout_seconds))

        return await _download()

    async def _upload_with_retry(
        self,
        chat_id: int,
        filename: str,
        content: bytes,
        message: str | None,
    ) -> Message:
        @self._retry
        async def _upload() -> Message:
            return await self._bot.send_document(
                chat_id=chat_id,
                document=BufferedInputFile(content, filename=filename),
                caption=message,
                request_timeout=int(self._timeout_seconds),
            )

        return await _upload()

    @staticmethod
    def _is_file_too_big(exc: TelegramBadRequest) -> bool:
        message = str(exc).lower()
        return "file is too big" in message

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
