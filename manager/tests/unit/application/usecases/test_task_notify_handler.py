import uuid
from unittest.mock import AsyncMock, Mock

from common.application import schemas
from common.domain import enums

from manager.application import dto
from manager.application.usecases import TaskNotifyHandleUsecase
from manager.domain import types


async def test_task_notify_handler_updates_status_and_commits() -> None:
    # Arrange
    obj = schemas.TaskNotifyResult(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        status=enums.TaskStatus.SUCCESS,
        error=None,
        msg="ok",
    )
    update_result = dto.TaskStatusDTO(
        id=types.TaskID(obj.id),
        user_id=types.UserID(uuid.uuid4()),
        status=enums.TaskStatus.SUCCESS,
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock()

    usecase = TaskNotifyHandleUsecase(tm=tm, task_repository=task_repository)

    # Act
    await usecase.execute(obj=obj)

    # Assert
    task_repository.set_task_status.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskUpdateStatusDTO(
            id=types.TaskID(obj.id),
            status=obj.status,
            error=obj.error,
            msg=obj.msg,
        ),
    )
    task_repository.create_task_result.assert_not_called()
    tx.commit.assert_awaited_once()


async def test_task_notify_handler_error_status_returns_none() -> None:
    # Arrange
    obj = schemas.TaskNotifyResult(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        status=enums.TaskStatus.ERROR,
        error="fail",
        msg="error",
    )
    update_result = dto.TaskStatusDTO(
        id=types.TaskID(obj.id),
        user_id=types.UserID(uuid.uuid4()),
        status=enums.TaskStatus.ERROR,
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock()

    usecase = TaskNotifyHandleUsecase(tm=tm, task_repository=task_repository)

    # Act
    await usecase.execute(obj=obj)

    # Assert
    task_repository.set_task_status.assert_awaited_once()
    task_repository.create_task_result.assert_not_called()
    tx.commit.assert_awaited_once()


async def test_task_notify_handler_creates_result_file() -> None:
    # Arrange
    obj = schemas.TaskNotifyResult(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        status=enums.TaskStatus.SUCCESS,
        error=None,
        msg="ok",
        result=schemas.TaskSubtitlingResultSchema(video_path="result/path"),
    )
    update_result = dto.TaskStatusDTO(
        id=types.TaskID(obj.id),
        user_id=types.UserID(uuid.uuid4()),
        status=enums.TaskStatus.SUCCESS,
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock()

    usecase = TaskNotifyHandleUsecase(tm=tm, task_repository=task_repository)

    # Act
    await usecase.execute(obj=obj)

    # Assert
    task_repository.create_task_result.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskResultCreateDTO(
            task_id=types.TaskID(obj.id),
            path="result/path",
        ),
    )
