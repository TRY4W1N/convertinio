from uuid import UUID

import pytest
from common.domain.enums import TaskType

from tests.unit.application.usecases.stub import FakeManagerClient
from tgbot.application.usecases.subtitling import SubtitlingUsecase


@pytest.mark.asyncio()
async def test_create_task_uses_subtitling_and_empty_params(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    result = await subtitling_usecase.create_task(user_id)

    # Assert
    assert result == task_id
    assert len(manager_client.created_payloads) == 1
    assert manager_client.created_telegram_ids == [user_id]
    payload = manager_client.created_payloads[0]
    assert payload.type == TaskType.SUBTITLING
    assert payload.params == {}


@pytest.mark.asyncio()
async def test_mark_ready_calls_manager_client(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await subtitling_usecase.mark_ready(task_id, user_id)

    # Assert
    assert manager_client.ready_ids == [task_id]
    assert manager_client.ready_telegram_ids == [user_id]


@pytest.mark.asyncio()
async def test_mark_reject_calls_manager_client(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await subtitling_usecase.mark_reject(task_id, user_id)

    # Assert
    assert manager_client.reject_ids == [task_id]
    assert manager_client.reject_telegram_ids == [user_id]
