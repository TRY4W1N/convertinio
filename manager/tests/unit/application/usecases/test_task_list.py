import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

from common.domain import enums

from manager.application import dto
from manager.application.usecases import TaskListUsecase
from manager.domain import models, types


async def test_task_list_returns_owner_tasks() -> None:
    # Arrange
    now = datetime.now(UTC)
    user_identity = models.UserIdentity(
        id=types.UserID(uuid.uuid4()),
        created_at=now,
        updated_at=now,
    )
    items = [
        dto.TaskListItemDTO(
            id=types.TaskID(uuid.uuid4()),
            type=enums.TaskType.SUBTITLING,
            status=enums.TaskStatus.CREATED,
            error=None,
            msg=None,
            created_at=now,
            updated_at=now,
        )
    ]

    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_tasks_by_user = AsyncMock(return_value=items)

    usecase = TaskListUsecase(
        tm=tm,
        task_repository=task_repository,
    )

    # Act
    result = await usecase.execute(user_identity=user_identity, limit=25)

    # Assert
    assert result == items
    task_repository.list_tasks_by_user.assert_awaited_once_with(
        tx=tx,
        user_id=user_identity.id,
        limit=25,
    )
