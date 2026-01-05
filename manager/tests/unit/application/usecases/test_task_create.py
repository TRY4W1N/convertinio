import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

from common.application import types as common_types
from common.domain import enums

from manager.application import dto
from manager.application.usecases import TaskCreateUsecase
from manager.domain import models, types


async def test_task_create_creates_task_and_commits() -> None:
    # Arrange
    user_id = types.UserID(uuid.uuid4())
    task = models.Task(
        id=types.TaskID(uuid.uuid4()),
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.create_task = AsyncMock(return_value=task)

    usecase = TaskCreateUsecase(tm=tm, task_repository=task_repository)

    # Act
    result = await usecase.execute(obj=obj)

    # Assert
    assert result == task
    task_repository.create_task.assert_awaited_once_with(tx=tx, obj=obj)
    tx.commit.assert_awaited_once()
