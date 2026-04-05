import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import dto, errors
from manager.application.usecases import TaskSendResultTelegramUsecase
from manager.domain import enums, models, types


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


def _make_delivery(
    task_id: types.TaskID,
    user_id: types.UserID,
    path: str,
    filename: str | None = None,
    channel: enums.TaskResultDeliveryChannel = enums.TaskResultDeliveryChannel.TELEGRAM,
) -> dto.TaskResultDeliveryDTO:
    return dto.TaskResultDeliveryDTO(
        delivery_id=uuid.uuid4(),
        task_result_id=uuid.uuid4(),
        task_id=task_id,
        user_id=user_id,
        channel=channel,
        path=path,
        filename=filename or path.rsplit("/", 1)[-1],
    )


def _make_telegram_identity(
    user_id: types.UserID,
    telegram_user_id: int,
) -> models.TelegramIdentity:
    now = datetime.now(UTC)
    return models.TelegramIdentity(
        id=uuid.uuid4(),
        user_id=user_id,
        telegram_user_id=telegram_user_id,
        username=f"user-{telegram_user_id}",
        created_at=now,
        updated_at=now,
    )


async def test_task_send_result_telegram_no_pending_deliveries_returns_zero() -> None:
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_result_deliveries = AsyncMock(return_value=[])
    task_repository.set_task_result_deliveries_status = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock()

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock()

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    result = await usecase.execute()

    assert result.success_cnt == 0
    assert result.failure_cnt == 0
    task_repository.list_task_result_deliveries.assert_awaited_once_with(
        tx=tx,
        channel=enums.TaskResultDeliveryChannel.TELEGRAM,
        status=enums.TaskResultDeliveryStatus.PENDING,
    )
    task_repository.set_task_result_deliveries_status.assert_not_called()
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_send_result_telegram_sends_and_updates_statuses() -> None:
    task_id = types.TaskID(uuid.uuid4())
    success_delivery = _make_delivery(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-1.mp4",
    )
    failure_delivery = _make_delivery(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-2.mp4",
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_result_deliveries = AsyncMock(
        return_value=[success_delivery, failure_delivery]
    )
    task_repository.set_task_result_deliveries_status = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock(side_effect=[b"ok", b"ok"])

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock(
        side_effect=[None, errors.TelegramFileError("fail")]
    )

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=[
            _make_telegram_identity(success_delivery.user_id, telegram_user_id=111),
            _make_telegram_identity(failure_delivery.user_id, telegram_user_id=222),
        ]
    )

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    result = await usecase.execute()

    assert result.success_cnt == 1
    assert result.failure_cnt == 1
    assert file_storage.download.await_count == 2
    assert telegram_file_storage.upload.await_count == 2
    telegram_file_storage.upload.assert_any_await(
        chat_id=111,
        filename=success_delivery.filename,
        content=b"ok",
        message="Задача была выполнена! 🚀",
    )
    assert task_repository.set_task_result_deliveries_status.await_count == 2
    task_repository.set_task_result_deliveries_status.assert_any_await(
        tx=tx,
        obj=dto.TaskResultDeliveryUpdateStatusDTO(
            ids=[success_delivery.delivery_id],
            status=enums.TaskResultDeliveryStatus.SENT,
        ),
    )
    task_repository.set_task_result_deliveries_status.assert_any_await(
        tx=tx,
        obj=dto.TaskResultDeliveryUpdateStatusDTO(
            ids=[failure_delivery.delivery_id],
            status=enums.TaskResultDeliveryStatus.FAILED,
        ),
    )
    tx.commit.assert_awaited_once()


async def test_task_send_result_telegram_update_failure_raises() -> None:
    task_id = types.TaskID(uuid.uuid4())
    delivery = _make_delivery(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-3.mp4",
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_result_deliveries = AsyncMock(return_value=[delivery])
    task_repository.set_task_result_deliveries_status = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    file_storage = Mock()
    file_storage.download = AsyncMock(return_value=b"ok")

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock(return_value=None)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        return_value=_make_telegram_identity(delivery.user_id, telegram_user_id=333)
    )

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute()


async def test_task_send_result_telegram_missing_identity_marks_failure() -> None:
    task_id = types.TaskID(uuid.uuid4())
    delivery = _make_delivery(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-4.mp4",
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_result_deliveries = AsyncMock(return_value=[delivery])
    task_repository.set_task_result_deliveries_status = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock()

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=errors.NotFoundError("not found")
    )

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    result = await usecase.execute()

    assert result.success_cnt == 0
    assert result.failure_cnt == 1
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    task_repository.set_task_result_deliveries_status.assert_any_await(
        tx=tx,
        obj=dto.TaskResultDeliveryUpdateStatusDTO(
            ids=[],
            status=enums.TaskResultDeliveryStatus.SENT,
        ),
    )
    task_repository.set_task_result_deliveries_status.assert_any_await(
        tx=tx,
        obj=dto.TaskResultDeliveryUpdateStatusDTO(
            ids=[delivery.delivery_id],
            status=enums.TaskResultDeliveryStatus.FAILED,
        ),
    )


async def test_task_send_result_telegram_uses_saved_filename() -> None:
    task_id = types.TaskID(uuid.uuid4())
    delivery = _make_delivery(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/internal-name.mp4",
        filename="user-facing_result.mp4",
    )
    tx = _make_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_task_result_deliveries = AsyncMock(return_value=[delivery])
    task_repository.set_task_result_deliveries_status = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock(return_value=b"ok")

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock(return_value=None)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        return_value=_make_telegram_identity(delivery.user_id, telegram_user_id=444)
    )

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    await usecase.execute()

    telegram_file_storage.upload.assert_awaited_once_with(
        chat_id=444,
        filename="user-facing_result.mp4",
        content=b"ok",
        message="Задача была выполнена! 🚀",
    )
    tx.commit.assert_awaited_once()
