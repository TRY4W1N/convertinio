import uuid
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import schemas
from common.application import types as common_types
from common.domain import enums

from manager.application import dto, errors
from manager.application.usecases import TaskSendProcessingUsecase
from manager.domain import types


async def test_task_send_processing_empty_returns_zero() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_tasks_for_processing = AsyncMock(return_value=[])
    task_repository.set_task_status_bulk = AsyncMock()

    task_publisher = Mock()
    task_publisher.publish = AsyncMock()

    usecase = TaskSendProcessingUsecase(
        tm=tm, task_repository=task_repository, task_publisher=task_publisher
    )

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 0
    assert result.failure_cnt == 0
    task_repository.set_task_status_bulk.assert_not_called()
    task_publisher.publish.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_send_processing_updates_success_and_failure() -> None:
    # Arrange
    task_success = schemas.TaskProcessingSchema(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        files=[],
    )
    task_failure = schemas.TaskProcessingSchema(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        files=[],
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_tasks_for_processing = AsyncMock(
        return_value=[task_success, task_failure]
    )
    task_repository.set_task_status_bulk = AsyncMock()

    task_publisher = Mock()
    task_publisher.publish = AsyncMock(
        side_effect=[None, errors.TaskPublisherError("fail")]
    )

    usecase = TaskSendProcessingUsecase(
        tm=tm, task_repository=task_repository, task_publisher=task_publisher
    )

    # Act
    result = await usecase.execute()

    # Assert
    assert result.success_cnt == 1
    assert result.failure_cnt == 1
    assert task_publisher.publish.await_count == 2
    assert task_repository.set_task_status_bulk.await_count == 2
    tx.commit.assert_awaited_once()

    failure_call = task_repository.set_task_status_bulk.await_args_list[0]
    success_call = task_repository.set_task_status_bulk.await_args_list[1]
    assert failure_call.kwargs["obj"] == dto.TaskUpdateStatusManyDTO(
        ids=[types.TaskID(task_failure.id)],
        status=enums.TaskStatus.ERROR,
        error="Failure send to worker",
    )
    assert success_call.kwargs["obj"] == dto.TaskUpdateStatusManyDTO(
        ids=[types.TaskID(task_success.id)],
        status=enums.TaskStatus.IN_QUEUE,
    )


async def test_task_send_processing_update_status_error_raises() -> None:
    # Arrange
    task = schemas.TaskProcessingSchema(
        id=types.TaskID(uuid.uuid4()),
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        files=[],
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.list_tasks_for_processing = AsyncMock(return_value=[task])
    task_repository.set_task_status_bulk = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    task_publisher = Mock()
    task_publisher.publish = AsyncMock(return_value=None)

    usecase = TaskSendProcessingUsecase(
        tm=tm, task_repository=task_repository, task_publisher=task_publisher
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute()
