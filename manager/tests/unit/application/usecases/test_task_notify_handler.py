import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

from common.application import schemas
from common.domain import enums as common_enums

from manager.application import dto, errors
from manager.application.usecases import TaskNotifyHandleUsecase
from manager.domain import enums, models, types


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


def _make_task_result(task_id: types.TaskID, path: str) -> models.TaskResult:
    now = datetime.now(UTC)
    return models.TaskResult(
        id=uuid.uuid4(),
        task_id=task_id,
        path=path,
        created_at=now,
        updated_at=now,
    )


def _make_telegram_identity(user_id: types.UserID) -> models.TelegramIdentity:
    now = datetime.now(UTC)
    return models.TelegramIdentity(
        id=uuid.uuid4(),
        user_id=user_id,
        telegram_user_id=12345,
        username="telegram-user",
        created_at=now,
        updated_at=now,
    )


async def test_task_notify_handler_updates_status_and_commits() -> None:
    obj = schemas.TaskNotifyResult(
        id=types.TaskID(uuid.uuid4()),
        type=common_enums.TaskType.SUBTITLING,
        status=common_enums.TaskStatus.SUCCESS,
        error=None,
        msg="ok",
    )
    update_result = dto.TaskStatusDTO(
        id=types.TaskID(obj.id),
        user_id=types.UserID(uuid.uuid4()),
        status=common_enums.TaskStatus.SUCCESS,
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock()
    task_repository.create_task_result_delivery = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock()

    usecase = TaskNotifyHandleUsecase(
        tm=tm,
        task_repository=task_repository,
        telegram_identity_repository=telegram_identity_repository,
    )

    await usecase.execute(obj=obj)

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
    task_repository.create_task_result_delivery.assert_not_called()
    telegram_identity_repository.get_by_user_id.assert_not_called()
    tx.commit.assert_awaited_once()


async def test_task_notify_handler_error_status_returns_none() -> None:
    obj = schemas.TaskNotifyResult(
        id=types.TaskID(uuid.uuid4()),
        type=common_enums.TaskType.SUBTITLING,
        status=common_enums.TaskStatus.ERROR,
        error="fail",
        msg="error",
    )
    update_result = dto.TaskStatusDTO(
        id=types.TaskID(obj.id),
        user_id=types.UserID(uuid.uuid4()),
        status=common_enums.TaskStatus.ERROR,
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock()
    task_repository.create_task_result_delivery = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock()

    usecase = TaskNotifyHandleUsecase(
        tm=tm,
        task_repository=task_repository,
        telegram_identity_repository=telegram_identity_repository,
    )

    await usecase.execute(obj=obj)

    task_repository.set_task_status.assert_awaited_once()
    task_repository.create_task_result.assert_not_called()
    task_repository.create_task_result_delivery.assert_not_called()
    telegram_identity_repository.get_by_user_id.assert_not_called()
    tx.commit.assert_awaited_once()


async def test_task_notify_handler_creates_result_and_delivery_for_telegram_user() -> (
    None
):
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    obj = schemas.TaskNotifyResult(
        id=task_id,
        type=common_enums.TaskType.SUBTITLING,
        status=common_enums.TaskStatus.SUCCESS,
        error=None,
        msg="ok",
        result=schemas.TaskSubtitlingResultSchema(video_path="result/path"),
    )
    update_result = dto.TaskStatusDTO(
        id=task_id,
        user_id=user_id,
        status=common_enums.TaskStatus.SUCCESS,
    )
    task_result = _make_task_result(task_id=task_id, path="result/path")
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock(return_value=task_result)
    task_repository.create_task_result_delivery = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        return_value=_make_telegram_identity(user_id=user_id)
    )

    usecase = TaskNotifyHandleUsecase(
        tm=tm,
        task_repository=task_repository,
        telegram_identity_repository=telegram_identity_repository,
    )

    await usecase.execute(obj=obj)

    task_repository.create_task_result.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskResultCreateDTO(
            task_id=task_id,
            path="result/path",
        ),
    )
    telegram_identity_repository.get_by_user_id.assert_awaited_once_with(
        tx=tx,
        user_id=user_id,
    )
    task_repository.create_task_result_delivery.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskResultDeliveryCreateDTO(
            task_result_id=task_result.id,
            channel=enums.TaskResultDeliveryChannel.TELEGRAM,
            status=enums.TaskResultDeliveryStatus.PENDING,
        ),
    )
    tx.commit.assert_awaited_once()


async def test_task_notify_handler_creates_result_without_delivery_for_web_user() -> (
    None
):
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    obj = schemas.TaskNotifyResult(
        id=task_id,
        type=common_enums.TaskType.SUBTITLING,
        status=common_enums.TaskStatus.SUCCESS,
        error=None,
        msg="ok",
        result=schemas.TaskSubtitlingResultSchema(video_path="result/path"),
    )
    update_result = dto.TaskStatusDTO(
        id=task_id,
        user_id=user_id,
        status=common_enums.TaskStatus.SUCCESS,
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.set_task_status = AsyncMock(return_value=update_result)
    task_repository.create_task_result = AsyncMock(
        return_value=_make_task_result(task_id=task_id, path="result/path")
    )
    task_repository.create_task_result_delivery = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=errors.NotFoundError("not found")
    )

    usecase = TaskNotifyHandleUsecase(
        tm=tm,
        task_repository=task_repository,
        telegram_identity_repository=telegram_identity_repository,
    )

    await usecase.execute(obj=obj)

    task_repository.create_task_result.assert_awaited_once()
    telegram_identity_repository.get_by_user_id.assert_awaited_once_with(
        tx=tx,
        user_id=user_id,
    )
    task_repository.create_task_result_delivery.assert_not_called()
    tx.commit.assert_awaited_once()
