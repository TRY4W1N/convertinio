import io
from unittest.mock import AsyncMock, Mock

import pytest
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.methods import GetFile

from manager.application import errors
from manager.infrastructure.telegram.file_storage import TelegramFileStorage


async def test_telegram_file_storage_download_returns_bytes() -> None:
    # Arrange
    bot = Mock()
    bot.download = AsyncMock(return_value=io.BytesIO(b"content"))
    storage = TelegramFileStorage(bot=bot)

    # Act
    result = await storage.download("file_id")

    # Assert
    assert result == b"content"
    bot.download.assert_awaited_once_with("file_id", timeout=30)


async def test_telegram_file_storage_download_invalid_file_id_raises_not_found() -> None:
    # Arrange
    bot = Mock()
    bot.download = AsyncMock(
        side_effect=TelegramBadRequest(
            method=GetFile(file_id="file_id"),
            message="Bad Request: file_id is invalid",
        )
    )
    storage = TelegramFileStorage(bot=bot)

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await storage.download("file_id")
    bot.download.assert_awaited_once_with("file_id", timeout=30)


async def test_telegram_file_storage_download_error_raises_telegram_error() -> None:
    # Arrange
    bot = Mock()
    bot.download = AsyncMock(
        side_effect=TelegramNetworkError(
            method=GetFile(file_id="file_id"),
            message="Network error",
        )
    )
    storage = TelegramFileStorage(bot=bot)

    # Act / Assert
    with pytest.raises(errors.TelegramFileError):
        await storage.download("file_id")
    bot.download.assert_awaited_once_with("file_id", timeout=30)
