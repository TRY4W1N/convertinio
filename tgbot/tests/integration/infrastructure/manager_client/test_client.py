from uuid import UUID, uuid4

import pytest
from common.domain.enums import TaskType

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    UserRegisterTelegramRequestSchema,
)
from tgbot.infrastructure.manager_client import ManagerClient, ManagerClientError
from tgbot.infrastructure.manager_client.const import (
    HEADER_BOT_API_TOKEN,
    HEADER_BOT_TELEGRAM_ID,
)


@pytest.mark.asyncio()
async def test_task_create_uses_schema_and_parses_response(
    manager_client: ManagerClient,
    api_server: tuple[str, str, dict[str, object]],
) -> None:
    # Arrange
    _, _, state = api_server
    payload = TaskCreateRequestSchema(
        type=TaskType.SUBTITLING,
        params={"lang": "ru", "tracks": [1, 2]},
    )

    # Act
    response = await manager_client.task_create(payload, user_id=111)

    # Assert
    assert isinstance(response.id, UUID)
    assert state["task_create_payload"] == {
        "type": "SUBTITLING",
        "params": {"lang": "ru", "tracks": [1, 2]},
    }
    assert state["task_create_headers"] == {
        HEADER_BOT_API_TOKEN: "token-123",
        HEADER_BOT_TELEGRAM_ID: "111",
    }


@pytest.mark.asyncio()
async def test_task_get_parses_response(
    manager_client: ManagerClient,
) -> None:
    # Arrange
    task_id = uuid4()

    # Act
    response = await manager_client.task_get(task_id, user_id=222)

    # Assert
    assert response.id == task_id
    assert response.type.value == "SUBTITLING"
    assert response.status.value == "READY_TO_QUEUE"


@pytest.mark.asyncio()
async def test_task_mark_ready_parses_response(
    manager_client: ManagerClient,
) -> None:
    # Arrange
    task_id = uuid4()

    # Act
    response = await manager_client.task_mark_ready(task_id, user_id=333)

    # Assert
    assert response.id == task_id
    assert response.status.value == "READY_TO_QUEUE"


@pytest.mark.asyncio()
async def test_task_mark_reject_parses_response(
    manager_client: ManagerClient,
) -> None:
    # Arrange
    task_id = uuid4()

    # Act
    response = await manager_client.task_mark_reject(task_id, user_id=444)

    # Assert
    assert response.id == task_id
    assert response.status.value == "REJECT"


@pytest.mark.asyncio()
async def test_task_create_raises_error_on_http_failure(
    manager_client: ManagerClient,
    api_server: tuple[str, str, dict[str, object]],
) -> None:
    # Arrange
    _, _, state = api_server
    state["task_create_error"] = {
        "status": 500,
        "payload": {"detail": "boom"},
    }
    payload = TaskCreateRequestSchema(
        type=TaskType.SUBTITLING,
        params={"lang": "ru"},
    )

    # Act
    with pytest.raises(ManagerClientError) as exc_info:
        await manager_client.task_create(payload, user_id=555)

    # Assert
    assert exc_info.value.status == 500
    assert exc_info.value.payload == {"detail": "boom"}


@pytest.mark.asyncio()
async def test_task_get_raises_error_with_text_payload(
    manager_client: ManagerClient,
    api_server: tuple[str, str, dict[str, object]],
) -> None:
    # Arrange
    _, _, state = api_server
    state["task_get_error"] = {
        "status": 502,
        "payload": "bad gateway",
        "content_type": "text/plain",
    }
    task_id = uuid4()

    # Act
    with pytest.raises(ManagerClientError) as exc_info:
        await manager_client.task_get(task_id, user_id=666)

    # Assert
    assert exc_info.value.status == 502
    assert exc_info.value.payload == "bad gateway"


@pytest.mark.asyncio()
async def test_user_register_telegram_sends_header_and_parses_response(
    manager_client: ManagerClient,
    api_server: tuple[str, str, dict[str, object]],
) -> None:
    # Arrange
    _, _, state = api_server
    payload = UserRegisterTelegramRequestSchema(
        telegram_user_id=123,
        username="bot_user",
    )

    # Act
    response = await manager_client.user_register_telegram(payload)

    # Assert
    assert response.provider_type == "TELEGRAM"
    assert state["user_register_telegram_headers"] == {
        HEADER_BOT_API_TOKEN: "token-123",
        HEADER_BOT_TELEGRAM_ID: None,
    }
    assert state["user_register_telegram_payload"] == {
        "telegram_user_id": 123,
        "username": "bot_user",
    }
