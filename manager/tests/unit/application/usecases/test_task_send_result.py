import uuid
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import dto, errors
from manager.application.usecases import TaskSendResultUsecase
from manager.domain import types


async def test_task_send_result_empty_returns_zero() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_result_transfer = AsyncMock(return_value=[])
    task_repository.delete_result_files = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock()

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock()

    usecase = TaskSendResultUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 0
    assert result.failure_cnt == 0
    task_repository.delete_result_files.assert_not_called()
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_send_result_sends_and_deletes_success() -> None:
    # Arrange
    success_result = dto.TaskResultTransferDTO(
        task_id=types.TaskID(uuid.uuid4()),
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-1",
    )
    failure_result = dto.TaskResultTransferDTO(
        task_id=types.TaskID(uuid.uuid4()),
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-2",
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_result_transfer = AsyncMock(
        return_value=[success_result, failure_result]
    )
    task_repository.delete_result_files = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock(side_effect=[b"ok", b"ok"])

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock(
        side_effect=[None, errors.TelegramFileError("fail")]
    )

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=[
            Mock(telegram_user_id=111),
            Mock(telegram_user_id=222),
        ]
    )

    usecase = TaskSendResultUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 1
    assert result.failure_cnt == 1
    assert file_storage.download.await_count == 2
    assert telegram_file_storage.upload.await_count == 2
    task_repository.delete_result_files.assert_awaited_once_with(
        tx=tx,
        task_ids=[success_result.task_id],
    )
    tx.commit.assert_awaited_once()


async def test_task_send_result_delete_failure_raises() -> None:
    # Arrange
    result_item = dto.TaskResultTransferDTO(
        task_id=types.TaskID(uuid.uuid4()),
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-3",
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_result_transfer = AsyncMock(return_value=[result_item])
    task_repository.delete_result_files = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    file_storage = Mock()
    file_storage.download = AsyncMock(return_value=b"ok")

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock(return_value=None)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        return_value=Mock(telegram_user_id=333)
    )

    usecase = TaskSendResultUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute()


async def test_task_send_result_web_user_logs_and_skips() -> None:
    # Arrange
    result_item = dto.TaskResultTransferDTO(
        task_id=types.TaskID(uuid.uuid4()),
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-4",
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_result_transfer = AsyncMock(return_value=[result_item])
    task_repository.delete_result_files = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock()

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=errors.NotFoundError.from_id(result_item.user_id)
    )

    usecase = TaskSendResultUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 0
    assert result.failure_cnt == 1
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    task_repository.delete_result_files.assert_awaited_once_with(tx=tx, task_ids=[])
