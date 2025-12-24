from uuid import UUID, uuid4

import pytest
from common.domain.enums import TaskType

from tgbot.application.schemas.manager.schemas import TaskCreateRequestSchema
from tgbot.infrastructure.manager_client import ManagerClient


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
    response = await manager_client.task_create(payload)

    # Assert
    assert isinstance(response.id, UUID)
    assert state["task_create_payload"] == {
        "type": "SUBTITLING",
        "params": {"lang": "ru", "tracks": [1, 2]},
    }


@pytest.mark.asyncio()
async def test_task_get_parses_response(
    manager_client: ManagerClient,
) -> None:
    # Arrange
    task_id = uuid4()

    # Act
    response = await manager_client.task_get(task_id)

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
    response = await manager_client.task_mark_ready(task_id)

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
    response = await manager_client.task_mark_reject(task_id)

    # Assert
    assert response.id == task_id
    assert response.status.value == "REJECT"
