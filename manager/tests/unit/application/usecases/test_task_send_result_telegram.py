import uuid
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import dto, errors
from manager.application.usecases import TaskSendResultTelegramUsecase
from manager.domain import types
from manager.domain.enums import TaskResultStatus


async def test_task_send_result_telegram_no_success_tasks_returns_zero() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_task_ids_by_status = AsyncMock(return_value=[])
    task_repository.select_task_results_for_tasks = AsyncMock()
    task_repository.update_task_results_status = AsyncMock()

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

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 0
    assert result.failure_cnt == 0
    task_repository.select_task_results_for_tasks.assert_not_called()
    task_repository.update_task_results_status.assert_not_called()
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_send_result_telegram_no_results_returns_zero() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.select_task_ids_by_status = AsyncMock(return_value=[task_id])
    task_repository.select_task_results_for_tasks = AsyncMock(return_value=[])
    task_repository.update_task_results_status = AsyncMock()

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

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 0
    assert result.failure_cnt == 0
    task_repository.select_task_results_for_tasks.assert_awaited_once_with(
        tx=tx,
        task_ids=[task_id],
    )
    task_repository.update_task_results_status.assert_not_called()
    file_storage.download.assert_not_called()
    telegram_file_storage.upload.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_send_result_telegram_sends_and_updates_success() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    success_result = dto.TaskResultTransferDTO(
        task_id=task_id,
        user_id=types.UserID(uuid.uuid4()),
        path="result/path-1",
    )
    failure_result = dto.TaskResultTransferDTO(
        task_id=task_id,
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
    task_repository.select_task_ids_by_status = AsyncMock(return_value=[task_id])
    task_repository.select_task_results_for_tasks = AsyncMock(
        return_value=[success_result, failure_result]
    )
    task_repository.update_task_results_status = AsyncMock()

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

    usecase = TaskSendResultTelegramUsecase(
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
    task_repository.update_task_results_status.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskResultUpdateStatusDTO(
            items=[
                dto.TaskResultKeyDTO(
                    task_id=success_result.task_id,
                    path=success_result.path,
                )
            ],
            status=TaskResultStatus.SENT,
        ),
    )
    tx.commit.assert_awaited_once()


async def test_task_send_result_telegram_update_failure_raises() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    result_item = dto.TaskResultTransferDTO(
        task_id=task_id,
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
    task_repository.select_task_ids_by_status = AsyncMock(return_value=[task_id])
    task_repository.select_task_results_for_tasks = AsyncMock(return_value=[result_item])
    task_repository.update_task_results_status = AsyncMock(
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

    usecase = TaskSendResultTelegramUsecase(
        tm=tm,
        task_repository=task_repository,
        file_storage=file_storage,
        telegram_file_storage=telegram_file_storage,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute()


async def test_task_send_result_telegram_web_user_logs_and_skips() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    result_item = dto.TaskResultTransferDTO(
        task_id=task_id,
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
    task_repository.select_task_ids_by_status = AsyncMock(return_value=[task_id])
    task_repository.select_task_results_for_tasks = AsyncMock(return_value=[result_item])
    task_repository.update_task_results_status = AsyncMock()

    file_storage = Mock()
    file_storage.download = AsyncMock()

    telegram_file_storage = Mock()
    telegram_file_storage.upload = AsyncMock()

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_user_id = AsyncMock(
        side_effect=errors.NotFoundError.from_id(result_item.user_id)
    )

    usecase = TaskSendResultTelegramUsecase(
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
    task_repository.update_task_results_status.assert_awaited_once_with(
        tx=tx,
        obj=dto.TaskResultUpdateStatusDTO(items=[], status=TaskResultStatus.SENT),
    )
    tx.commit.assert_awaited_once()
