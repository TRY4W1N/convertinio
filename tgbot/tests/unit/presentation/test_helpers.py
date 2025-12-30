from datetime import UTC, datetime

import pytest
from aiogram.types import CallbackQuery, Chat, InaccessibleMessage, Message, Update, User

from tgbot.presentation.helpers import message_from_update, user_id, username


def _message(*, username_value: str | None = "tester") -> Message:
    user = User(
        id=123,
        is_bot=False,
        first_name="Test",
        username=username_value,
    )
    chat = Chat(id=123, type="private")
    return Message(
        message_id=1,
        date=datetime.now(tz=UTC),
        chat=chat,
        from_user=user,
    )


def _message_without_user() -> Message:
    chat = Chat(id=123, type="private")
    return Message(
        message_id=1,
        date=datetime.now(tz=UTC),
        chat=chat,
        from_user=None,
    )


@pytest.mark.asyncio()
async def test_message_from_update_returns_message() -> None:
    # Arrange
    message = _message()
    update = Update(update_id=1, message=message)

    # Act
    result = message_from_update(update)

    # Assert
    assert result is message


@pytest.mark.asyncio()
async def test_message_from_update_returns_callback_message() -> None:
    # Arrange
    message = _message()
    callback_query = CallbackQuery(
        id="cb-1",
        from_user=User(id=123, is_bot=False, first_name="Test"),
        chat_instance="chat-1",
        message=message,
    )
    update = Update(update_id=1, callback_query=callback_query)

    # Act
    result = message_from_update(update)

    # Assert
    assert result is message


@pytest.mark.asyncio()
async def test_message_from_update_returns_none_for_inaccessible_message() -> None:
    # Arrange
    chat = Chat(id=123, type="private")
    inaccessible_message = InaccessibleMessage(chat=chat, message_id=1, date=0)
    callback_query = CallbackQuery(
        id="cb-1",
        from_user=User(id=123, is_bot=False, first_name="Test"),
        chat_instance="chat-1",
        message=inaccessible_message,
    )
    update = Update(update_id=1, callback_query=callback_query)

    # Act
    result = message_from_update(update)

    # Assert
    assert result is None


@pytest.mark.asyncio()
async def test_user_id_returns_user_id() -> None:
    # Arrange
    message = _message()

    # Act
    result = user_id(message)

    # Assert
    assert result == 123


@pytest.mark.asyncio()
async def test_user_id_raises_without_user() -> None:
    # Arrange
    message = _message_without_user()

    # Act / Assert
    with pytest.raises(ValueError):
        user_id(message)


@pytest.mark.asyncio()
async def test_username_returns_username() -> None:
    # Arrange
    message = _message(username_value="tester")

    # Act
    result = username(message)

    # Assert
    assert result == "tester"


@pytest.mark.asyncio()
async def test_username_falls_back_to_full_name() -> None:
    # Arrange
    message = _message(username_value=None)

    # Act
    result = username(message)

    # Assert
    assert result == "Test"


@pytest.mark.asyncio()
async def test_username_raises_without_user() -> None:
    # Arrange
    message = _message_without_user()

    # Act / Assert
    with pytest.raises(ValueError):
        username(message)
