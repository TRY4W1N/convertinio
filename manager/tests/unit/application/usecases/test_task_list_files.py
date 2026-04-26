import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.domain import enums

from manager.application import errors
from manager.application.usecases import TaskListFilesUsecase
from manager.domain import models, types


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    return tx


def _make_user_identity(user_id: types.UserID) -> models.UserIdentity:
    now = datetime.now(UTC)
    return models.UserIdentity(id=user_id, created_at=now, updated_at=now)


def _make_file(task_id: types.TaskID, name: str) -> models.TaskFile:
    now = datetime.now(UTC)
    return models.TaskFile(
        id=uuid.uuid4(),
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path=f"upload/{task_id}/{name}",
        filename=name,
        created_at=now,
        updated_at=now,
    )


async def test_task_list_files_returns_files_for_owner() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    files = [_make_file(task_id, "one.mp4"), _make_file(task_id, "two.mp4")]
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_files_by_task = AsyncMock(return_value=files)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskListFilesUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    result = await usecase.execute(task_id=task_id, user_identity=user_identity)

    assert result == files
    task_repository.list_task_files_by_task.assert_awaited_once_with(
        tx=tx,
        task_id=task_id,
    )


async def test_task_list_files_not_owner_raises_not_found() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_identity = _make_user_identity(types.UserID(uuid.uuid4()))
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_files_by_task = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    usecase = TaskListFilesUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    with pytest.raises(errors.NotFoundError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)

    task_repository.list_task_files_by_task.assert_not_called()
