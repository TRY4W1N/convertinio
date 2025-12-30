from types import SimpleNamespace

import pytest

from tests.unit.presentation.stub import FakeMessage
from tgbot.infrastructure.manager_client import ManagerClientUnauthorizedError
from tgbot.presentation import messages
from tgbot.presentation.error_handlers import manager_unauthorized_error_handler


@pytest.mark.asyncio()
async def test_manager_unauthorized_error_handler_sends_message() -> None:
    # Arrange
    message = FakeMessage()
    update = SimpleNamespace(message=message, callback_query=None)
    event = SimpleNamespace(
        update=update,
        exception=ManagerClientUnauthorizedError(
            status=401,
            message="unauthorized",
            payload=None,
            error_code="unauthorized",
        ),
    )

    # Act
    handled = await manager_unauthorized_error_handler(event)

    # Assert
    assert handled is True
    message.answer.assert_awaited_once_with(messages.UNAUTHORIZED_TEXT)


@pytest.mark.asyncio()
async def test_manager_unauthorized_error_handler_ignores_other_errors() -> None:
    # Arrange
    message = FakeMessage()
    update = SimpleNamespace(message=message, callback_query=None)
    event = SimpleNamespace(update=update, exception=RuntimeError("boom"))

    # Act
    handled = await manager_unauthorized_error_handler(event)

    # Assert
    assert handled is False
    message.answer.assert_not_called()
