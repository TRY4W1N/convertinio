import uuid
from unittest.mock import AsyncMock, Mock

from common.application import schemas
from common.domain import enums

from worker.application.usecases.file_analysis import FileAnalysisUsecase


def _make_processing_schema(
    *,
    file_type: enums.FileType = enums.FileType.VIDEO,
    analysis_type: enums.FileAnalysisType = enums.FileAnalysisType.MEDIA_INFO,
) -> schemas.FileAnalysisProcessingSchema:
    return schemas.FileAnalysisProcessingSchema(
        task_id=uuid.uuid4(),
        file_id=uuid.uuid4(),
        file_type=file_type,
        file_path="upload/file.mp4",
        analysis_type=analysis_type,
    )


async def test_file_analysis_usecase_success_notifies_processing_and_success() -> None:
    obj = _make_processing_schema()
    file_analyzer = Mock()
    file_analyzer.analyze = Mock(
        return_value=schemas.VideoFileAnalysisResultSchema(
            kind=enums.FileType.VIDEO,
            duration_seconds=12.0,
        )
    )
    notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(return_value=b"video")
    usecase = FileAnalysisUsecase(
        file_analyzer=file_analyzer,
        file_analysis_notifier=notifier,
        file_storage=file_storage,
    )

    await usecase.execute(obj=obj)

    assert notifier.notify.await_count == 2
    first_message = notifier.notify.await_args_list[0].kwargs["message"]
    second_message = notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.FileAnalysisStatus.PROCESSING
    assert second_message.status == enums.FileAnalysisStatus.SUCCESS
    assert second_message.result is not None


async def test_file_analysis_usecase_rejects_unsupported_file_type() -> None:
    obj = _make_processing_schema(file_type=enums.FileType.SUBTITLE)
    notifier = AsyncMock()
    usecase = FileAnalysisUsecase(
        file_analyzer=Mock(),
        file_analysis_notifier=notifier,
        file_storage=AsyncMock(),
    )

    await usecase.execute(obj=obj)

    message = notifier.notify.await_args.kwargs["message"]
    assert message.status == enums.FileAnalysisStatus.ERROR
    assert message.error == "analysis_unsupported_file_type"


async def test_file_analysis_usecase_processing_error_notifies_error() -> None:
    obj = _make_processing_schema()
    file_analyzer = Mock()
    file_analyzer.analyze = Mock(side_effect=RuntimeError("boom"))
    notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(return_value=b"video")
    usecase = FileAnalysisUsecase(
        file_analyzer=file_analyzer,
        file_analysis_notifier=notifier,
        file_storage=file_storage,
    )

    await usecase.execute(obj=obj)

    assert notifier.notify.await_count == 2
    message = notifier.notify.await_args_list[1].kwargs["message"]
    assert message.status == enums.FileAnalysisStatus.ERROR
    assert message.error == "analysis_processing_error"
