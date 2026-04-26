import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.domain import enums

from manager.application import errors
from manager.application.usecases.task_file_analysis_start import (
    TaskFileAnalysisStartUsecase,
)
from manager.domain import models, types


def _make_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


def _make_task_file(task_id: types.TaskID, file_id: uuid.UUID) -> models.TaskFile:
    now = datetime.now(UTC)
    return models.TaskFile(
        id=file_id,
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path="upload/file.mp4",
        filename="file.mp4",
        created_at=now,
        updated_at=now,
    )


def _make_analysis(task_id: types.TaskID, file_id: uuid.UUID) -> models.TaskFileAnalysis:
    now = datetime.now(UTC)
    return models.TaskFileAnalysis(
        id=uuid.uuid4(),
        task_id=task_id,
        file_id=file_id,
        file_type=enums.FileType.VIDEO,
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
        status=enums.FileAnalysisStatus.READY_TO_QUEUE,
        payload=None,
        error=None,
        msg=None,
        created_at=now,
        updated_at=now,
    )


async def test_task_file_analysis_start_creates_new_analysis() -> None:
    task_id = types.TaskID(uuid.uuid4())
    file_id = uuid.uuid4()
    user_identity = Mock()
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.get_task_file_by_task_and_file = AsyncMock(
        return_value=_make_task_file(task_id, file_id)
    )
    task_repository.create_task_file_analysis = AsyncMock(
        return_value=(_make_analysis(task_id, file_id), True)
    )
    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskFileAnalysisStartUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    result = await usecase.execute(
        task_id=task_id,
        file_id=file_id,
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
        user_identity=user_identity,
    )

    assert result.created is True
    assert result.analysis.file_id == file_id
    tx.commit.assert_awaited_once()


async def test_task_file_analysis_start_returns_existing_analysis_without_retry() -> (
    None
):
    task_id = types.TaskID(uuid.uuid4())
    file_id = uuid.uuid4()
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.get_task_file_by_task_and_file = AsyncMock(
        return_value=_make_task_file(task_id, file_id)
    )
    task_repository.create_task_file_analysis = AsyncMock(
        return_value=(_make_analysis(task_id, file_id), False)
    )
    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskFileAnalysisStartUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    result = await usecase.execute(
        task_id=task_id,
        file_id=file_id,
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
        user_identity=Mock(),
    )

    assert result.created is False
    tx.commit.assert_awaited_once()


async def test_task_file_analysis_start_rejects_non_video_file() -> None:
    task_id = types.TaskID(uuid.uuid4())
    file_id = uuid.uuid4()
    now = datetime.now(UTC)
    tx = _make_tx()
    tm = Mock()
    tm.begin = Mock(return_value=tx)
    task_repository = Mock()
    task_repository.get_task_file_by_task_and_file = AsyncMock(
        return_value=models.TaskFile(
            id=file_id,
            task_id=task_id,
            typeof=enums.FileType.SUBTITLE,
            path="upload/file.srt",
            filename="file.srt",
            created_at=now,
            updated_at=now,
        )
    )
    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskFileAnalysisStartUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    with pytest.raises(errors.AnalysisUnsupportedFileTypeError):
        await usecase.execute(
            task_id=task_id,
            file_id=file_id,
            analysis_type=enums.FileAnalysisType.MEDIA_INFO,
            user_identity=Mock(),
        )
