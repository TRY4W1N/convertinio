import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums
from s3lib.exception import S3Error

from manager.application import errors
from manager.application.usecases import TaskDownloadResultUsecase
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


def _make_task(
    task_id: types.TaskID,
    user_id: types.UserID,
    status: enums.TaskStatus = enums.TaskStatus.SUCCESS,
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
        filename="video_result.mp4",
        created_at=now,
        updated_at=now,
    )


async def test_task_download_result_returns_stream_for_owner() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task(task_id=task_id, user_id=user_id)
    result_model = _make_result(task_id=task_id, path="result/out.mp4")
    stream = Mock()
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.get_task_result_by_id = AsyncMock(return_value=result_model)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.download_stream = AsyncMock(return_value=stream)

    usecase = TaskDownloadResultUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
        file_storage=file_storage,
    )

    result = await usecase.execute(
        task_id=task_id,
        result_id=result_model.id,
        user_identity=user_identity,
    )

    assert result.result == result_model
    assert result.stream is stream
    assert result.filename == "video_result.mp4"
    task_repository.get_task_result_by_id.assert_awaited_once_with(
        tx=tx,
        task_id=task_id,
        result_id=result_model.id,
    )
    file_storage.download_stream.assert_awaited_once_with("result/out.mp4")


async def test_task_download_result_not_owner_raises_not_found() -> None:
    task_id = types.TaskID(uuid.uuid4())
    result_id = uuid.uuid4()
    user_identity = _make_user_identity(types.UserID(uuid.uuid4()))
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()
    task_repository.get_task_result_by_id = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    file_storage = Mock()
    file_storage.download_stream = AsyncMock()

    usecase = TaskDownloadResultUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
        file_storage=file_storage,
    )

    with pytest.raises(errors.NotFoundError):
        await usecase.execute(
            task_id=task_id,
            result_id=result_id,
            user_identity=user_identity,
        )

    task_repository.get_task.assert_not_called()
    task_repository.get_task_result_by_id.assert_not_called()
    file_storage.download_stream.assert_not_called()


async def test_task_download_result_not_success_raises_result_not_ready() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task(
        task_id=task_id,
        user_id=user_id,
        status=enums.TaskStatus.PROCESSING,
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.get_task_result_by_id = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.download_stream = AsyncMock()

    usecase = TaskDownloadResultUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
        file_storage=file_storage,
    )

    with pytest.raises(errors.ResultNotReadyError):
        await usecase.execute(
            task_id=task_id,
            result_id=uuid.uuid4(),
            user_identity=user_identity,
        )

    task_repository.get_task_result_by_id.assert_not_called()
    file_storage.download_stream.assert_not_called()


async def test_task_download_result_storage_error_raises_result_unavailable() -> None:
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    task = _make_task(task_id=task_id, user_id=user_id)
    result_model = _make_result(task_id=task_id, path="result/out.mp4")
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.get_task_result_by_id = AsyncMock(return_value=result_model)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.download_stream = AsyncMock(side_effect=S3Error("unavailable"))

    usecase = TaskDownloadResultUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
        file_storage=file_storage,
    )

    with pytest.raises(errors.ResultUnavailableError):
        await usecase.execute(
            task_id=task_id,
            result_id=result_model.id,
            user_identity=user_identity,
        )
