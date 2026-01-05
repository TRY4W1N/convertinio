from unittest.mock import AsyncMock, Mock

import pytest
from aiogram.exceptions import TelegramBadRequest, TelegramNetworkError
from aiogram.methods import SendMessage

from manager.application import errors
from manager.infrastructure.telegram.notifier import TelegramNotifier


async def test_telegram_notifier_send_message_retries_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    async def _no_sleep(_: float) -> None:
        return None

    monkeypatch.setattr("backoff._async.asyncio.sleep", _no_sleep)
    bot = Mock()
    bot.send_message = AsyncMock(
        side_effect=[
            TelegramNetworkError(
                method=SendMessage(chat_id=1, text="msg"),
                message="Network error",
            ),
            None,
        ]
    )
    notifier = TelegramNotifier(bot=bot, retry_max_tries=2)

    # Act
    await notifier.send_message(chat_id=1, message="msg")

    # Assert
    assert bot.send_message.await_count == 2


async def test_telegram_notifier_send_message_invalid_chat_id_raises_not_found() -> None:
    # Arrange
    bot = Mock()
    bot.send_message = AsyncMock(
        side_effect=TelegramBadRequest(
            method=SendMessage(chat_id=1, text="msg"),
            message="Bad Request: chat not found",
        )
    )
    notifier = TelegramNotifier(bot=bot, retry_max_tries=3)

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await notifier.send_message(chat_id=1, message="msg")
    bot.send_message.assert_awaited_once_with(
        chat_id=1,
        text="msg",
        request_timeout=30,
    )
