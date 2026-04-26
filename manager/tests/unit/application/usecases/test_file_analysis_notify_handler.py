import uuid
from unittest.mock import AsyncMock, Mock

from common.application import schemas
from common.domain import enums

from manager.application.usecases.file_analysis_notify_handler import (
    FileAnalysisNotifyHandleUsecase,
)


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


async def test_file_analysis_notify_handler_updates_analysis_only() -> None:
    obj = schemas.FileAnalysisNotifySchema(
        task_id=uuid.uuid4(),
        file_id=uuid.uuid4(),
        file_type=enums.FileType.VIDEO,
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
        status=enums.FileAnalysisStatus.SUCCESS,
        result=schemas.VideoFileAnalysisResultSchema(
            kind=enums.FileType.VIDEO,
            duration_seconds=1.0,
        ),
    )
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.get_task_file_by_task_and_file = AsyncMock(
        return_value=Mock(id=obj.file_id)
    )
    task_repository.get_task_file_analysis = AsyncMock(return_value=Mock())
    task_repository.update_task_file_analysis = AsyncMock()

    usecase = FileAnalysisNotifyHandleUsecase(
        tm=tm,
        task_repository=task_repository,
    )

    await usecase.execute(obj=obj)

    task_repository.get_task_file_by_task_and_file.assert_awaited_once()
    task_repository.get_task_file_analysis.assert_awaited_once()
    task_repository.update_task_file_analysis.assert_awaited_once()
    tx.commit.assert_awaited_once()
