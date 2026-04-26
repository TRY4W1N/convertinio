import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums

from manager.application import errors
from manager.application.usecases import TaskListResultsUsecase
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


def _make_task(task_id: types.TaskID, user_id: types.UserID) -> models.Task:
    return _make_task_with_status(
        task_id=task_id,
        user_id=user_id,
        status=enums.TaskStatus.SUCCESS,
    )


def _make_task_with_status(
    task_id: types.TaskID,
    user_id: types.UserID,
    status: enums.TaskStatus,
) -> models.Task:
    now = datetime.now(UTC)
    return models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=status,
        error=None,
        msg=None,
        created_at=now,
        updated_at=now,
    )


def _make_result(task_id: types.TaskID, path: str) -> models.TaskResult:
    now = datetime.now(UTC)
    return models.TaskResult(
        id=uuid.uuid4(),
        task_id=task_id,
        path=path,
        filename=path.rsplit("/", 1)[-1],
        created_at=now,
        updated_at=now,
    )


async def test_task_list_results_returns_results_for_owner() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task(task_id=task_id, user_id=user_id)
    results = [
        _make_result(task_id=task_id, path="result/1.mp4"),
        _make_result(task_id=task_id, path="result/2.mp4"),
    ]
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.list_task_results_by_task = AsyncMock(return_value=results)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskListResultsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    result = await usecase.execute(task_id=task_id, user_identity=user_identity)

    assert result == results
    task_repository.list_task_results_by_task.assert_awaited_once_with(
        tx=tx,
        task_id=task_id,
    )


async def test_task_list_results_not_owner_raises_not_found() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_identity = _make_user_identity(types.UserID(uuid.uuid4()))
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()
    task_repository.list_task_results_by_task = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    usecase = TaskListResultsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    with pytest.raises(errors.NotFoundError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)

    task_repository.get_task.assert_not_called()
    task_repository.list_task_results_by_task.assert_not_called()


async def test_task_list_results_not_success_raises_result_not_ready() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task_with_status(
        task_id=task_id,
        user_id=user_id,
        status=enums.TaskStatus.PROCESSING,
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.list_task_results_by_task = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskListResultsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    with pytest.raises(errors.ResultNotReadyError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)

    task_repository.list_task_results_by_task.assert_not_called()


async def test_task_list_results_empty_results_raise_result_not_ready() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task(task_id=task_id, user_id=user_id)
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.list_task_results_by_task = AsyncMock(return_value=[])

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskListResultsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    with pytest.raises(errors.ResultNotReadyError):
        await usecase.execute(task_id=task_id, user_identity=user_identity)
