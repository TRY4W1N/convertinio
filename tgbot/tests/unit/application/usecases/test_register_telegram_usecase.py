import pytest

from tests.unit.application.usecases.stub import FakeManagerClient
from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase


@pytest.mark.asyncio()
async def test_register_telegram_sends_payload(
    register_telegram_usecase: RegisterTelegramUsecase,
    manager_client: FakeManagerClient,
    user_id: int,
) -> None:
    # Arrange
    username = "test_user"

    # Act
    response = await register_telegram_usecase.register(user_id, username)

    # Assert
    assert response.provider_type == "TELEGRAM"
    assert response.provider_id == str(user_id)
    assert len(manager_client.register_payloads) == 1
    payload = manager_client.register_payloads[0]
    assert payload.telegram_user_id == user_id
    assert payload.username == username
