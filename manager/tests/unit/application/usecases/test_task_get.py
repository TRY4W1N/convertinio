import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums

from manager.application import errors
from manager.application.usecases import TaskGetUsecase
from manager.domain import models, types


async def test_task_get_returns_task_for_owner() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskGetUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act
    result = await usecase.execute(id=task_id, user_identity=user_identity)

    # Assert
    assert result == task
    authorization_service.is_owner_task.assert_awaited_once_with(
        tx=tx, user_identity=user_identity, task_id=task_id
    )
    task_repository.get_task.assert_awaited_once_with(tx=tx, id=task_id)


async def test_task_get_not_owner_raises_not_found() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=types.UserID(uuid.uuid4()),
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    usecase = TaskGetUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await usecase.execute(id=task_id, user_identity=user_identity)
    task_repository.get_task.assert_not_called()
