import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums

from manager.application import dto, errors
from manager.application.usecases import TaskMarkReadyUsecase
from manager.domain import models, types


async def test_task_mark_ready_updates_status_for_owner() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    status = dto.TaskStatusDTO(
        id=task_id, user_id=user_id, status=enums.TaskStatus.READY_TO_QUEUE
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(
        return_value=models.Task(
            id=task_id,
            user_id=user_id,
            type=enums.TaskType.SUBTITLING,
            params=common_types.ParamMap({"font_size": 20}),
            status=enums.TaskStatus.CREATED,
            error=None,
            msg=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    task_repository.set_task_status = AsyncMock(return_value=status)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskMarkReadyUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act
    result = await usecase.execute(task_id=task_id, user_identity=user_identity)

    # Assert
    assert result == status
    authorization_service.is_owner_task.assert_awaited_once_with(
        tx=tx, user_identity=user_identity, task_id=task_id
    )
    task_repository.set_task_status.assert_awaited_once()
    tx.commit.assert_awaited_once()


async def test_task_mark_ready_not_owner_raises_not_found() -> None:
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
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()
    task_repository.set_task_status = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    usecase = TaskMarkReadyUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)
    task_repository.set_task_status.assert_not_called()


async def test_task_mark_ready_cutting_without_analysis_raises_invalid_operation() -> (
    None
):
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(
        return_value=models.Task(
            id=task_id,
            user_id=user_id,
            type=enums.TaskType.VIDEO_CUTTING,
            params=common_types.ParamMap({"start_seconds": 1.0, "end_seconds": 2.0}),
            status=enums.TaskStatus.CREATED,
            error=None,
            msg=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    task_repository.list_task_files_by_task = AsyncMock(return_value=[])
    task_repository.set_task_status = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskMarkReadyUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidOperationError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)
    task_repository.set_task_status.assert_not_called()
