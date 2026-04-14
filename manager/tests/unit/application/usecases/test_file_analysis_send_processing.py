import uuid
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import schemas
from common.domain import enums

from manager.application import errors
from manager.application.usecases.file_analysis_send_processing import (
    FileAnalysisSendProcessingUsecase,
)


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


def _make_processing_item() -> schemas.FileAnalysisProcessingSchema:
    return schemas.FileAnalysisProcessingSchema(
        task_id=uuid.uuid4(),
        file_id=uuid.uuid4(),
        file_type=enums.FileType.VIDEO,
        file_path="upload/task/file.mp4",
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
    )


async def test_file_analysis_send_processing_updates_success_and_failure() -> None:
    first_item = _make_processing_item()
    second_item = _make_processing_item()
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.list_task_file_analyses_for_processing = AsyncMock(
        return_value=[first_item, second_item]
    )
    task_repository.update_task_file_analysis = AsyncMock()
    publisher = Mock()
    publisher.publish = AsyncMock(side_effect=[None, errors.TaskPublisherError("fail")])

    usecase = FileAnalysisSendProcessingUsecase(
        tm=tm,
        task_repository=task_repository,
        file_analysis_publisher=publisher,
    )

    result = await usecase.execute()

    assert result.success_cnt == 1
    assert result.failure_cnt == 1
    assert publisher.publish.await_count == 2
    assert task_repository.update_task_file_analysis.await_count == 2
    tx.commit.assert_awaited_once()


async def test_file_analysis_send_processing_update_error_raises() -> None:
    item = _make_processing_item()
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.list_task_file_analyses_for_processing = AsyncMock(
        return_value=[item]
    )
    task_repository.update_task_file_analysis = AsyncMock(
        side_effect=errors.TaskRepositoryError("boom")
    )
    publisher = Mock()
    publisher.publish = AsyncMock(return_value=None)

    usecase = FileAnalysisSendProcessingUsecase(
        tm=tm,
        task_repository=task_repository,
        file_analysis_publisher=publisher,
    )

    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute()
