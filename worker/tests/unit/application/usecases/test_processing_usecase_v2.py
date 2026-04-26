import uuid
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

from common.application import schemas
from common.domain import enums
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
    TaskVideoJoiningParamsDTO,
)
from common.domain.enums import CompressLevel, VideoFormat

from worker.application.usecases.processing_usecase_v2 import ProcessingUsecaseV2
from worker.domain.dto.task_v2 import VideoProcessingResultDTO


async def test_process_subtitling_success_notifies_and_processes() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        ),
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.SUBTITLE,
            path="subs.srt",
            created_at=datetime.now(),
        ),
    ]
    params = TaskSubtitlingParamsDTO(font_size=24)
    video_processor = MagicMock()
    video_processor.process_subtitling.return_value = VideoProcessingResultDTO(
        content=b"processed",
        fmt=VideoFormat.MP4,
    )
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(side_effect=[b"video", b"subs"])
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_subtitling(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.SUBTITLING
    assert second_message.status == enums.TaskStatus.SUCCESS
    assert second_message.type == enums.TaskType.SUBTITLING
    assert second_message.result is not None
    assert second_message.result.video_path.startswith(f"result/{task_id}/")
    file_storage.download.assert_any_await("video.mp4")
    file_storage.download.assert_any_await("subs.srt")
    assert file_storage.upload.await_count == 1
    upload_kwargs = file_storage.upload.await_args.kwargs
    assert upload_kwargs["ttl_seconds"] == 172800
    assert upload_kwargs["path"].startswith(f"result/{task_id}/")
    video_processor.process_subtitling.assert_called_once_with(
        task_id=task_id,
        video=b"video",
        srt=b"subs",
        params=params,
    )


async def test_process_subtitling_missing_files_notifies_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        )
    ]
    params = TaskSubtitlingParamsDTO(font_size=18)
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_subtitling(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.SUBTITLING
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.SUBTITLING
    assert second_message.msg == "Missing files for subtitling task"
    assert second_message.result is None
    assert file_storage.download.await_count == 0
    assert file_storage.upload.await_count == 0
    video_processor.process_subtitling.assert_not_called()


async def test_process_subtitling_processor_error_notifies_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        ),
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.SUBTITLE,
            path="subs.srt",
            created_at=datetime.now(),
        ),
    ]
    params = TaskSubtitlingParamsDTO(font_size=12)
    video_processor = MagicMock()
    video_processor.process_subtitling.side_effect = RuntimeError("boom")
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(side_effect=[b"video", b"subs"])
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_subtitling(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.SUBTITLING
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.SUBTITLING
    assert second_message.msg == "Task processing error"
    assert second_message.result is None
    assert file_storage.upload.await_count == 0


async def test_process_compression_success_notifies_and_processes() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        )
    ]
    params = TaskCompressionParamsDTO(level=CompressLevel.STRONG)
    video_processor = MagicMock()
    video_processor.process_compression.return_value = VideoProcessingResultDTO(
        content=b"compressed",
        fmt=VideoFormat.MP4,
    )
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(return_value=b"video")
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_compression(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.COMPRESSION
    assert second_message.status == enums.TaskStatus.SUCCESS
    assert second_message.type == enums.TaskType.COMPRESSION
    assert second_message.result is not None
    assert second_message.result.video_path.startswith(f"result/{task_id}/")
    file_storage.download.assert_awaited_once_with("video.mp4")
    assert file_storage.upload.await_count == 1
    upload_kwargs = file_storage.upload.await_args.kwargs
    assert upload_kwargs["ttl_seconds"] == 172800
    assert upload_kwargs["path"].startswith(f"result/{task_id}/")
    video_processor.process_compression.assert_called_once_with(
        task_id=task_id,
        video=b"video",
        params=params,
    )


async def test_process_compression_missing_video_notifies_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files: list[schemas.FileProcessingSchema] = []
    params = TaskCompressionParamsDTO(level=CompressLevel.LIGHT)
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_compression(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.COMPRESSION
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.COMPRESSION
    assert second_message.msg == "Missing files for compression task"
    assert second_message.result is None
    assert file_storage.download.await_count == 0
    assert file_storage.upload.await_count == 0
    video_processor.process_compression.assert_not_called()


async def test_process_convertation_success_notifies_and_processes() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        )
    ]
    params = TaskConvertationParamsDTO(to_format=VideoFormat.MKV)
    video_processor = MagicMock()
    video_processor.process_convertation.return_value = VideoProcessingResultDTO(
        content=b"converted",
        fmt=VideoFormat.MKV,
    )
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(return_value=b"video")
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_convertation(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.CONVERTATION
    assert second_message.status == enums.TaskStatus.SUCCESS
    assert second_message.type == enums.TaskType.CONVERTATION
    assert second_message.result is not None
    assert second_message.result.video_path.startswith(f"result/{task_id}/")
    file_storage.download.assert_awaited_once_with("video.mp4")
    assert file_storage.upload.await_count == 1
    upload_kwargs = file_storage.upload.await_args.kwargs
    assert upload_kwargs["ttl_seconds"] == 172800
    assert upload_kwargs["path"].startswith(f"result/{task_id}/")
    video_processor.process_convertation.assert_called_once_with(
        task_id=task_id,
        video=b"video",
        params=params,
    )


async def test_process_convertation_missing_video_notifies_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files: list[schemas.FileProcessingSchema] = []
    params = TaskConvertationParamsDTO(to_format=VideoFormat.MP4)
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_convertation(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.CONVERTATION
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.CONVERTATION
    assert second_message.msg == "Missing files for convertation task"
    assert second_message.result is None
    assert file_storage.download.await_count == 0
    assert file_storage.upload.await_count == 0
    video_processor.process_convertation.assert_not_called()


async def test_process_join_video_wrong_type_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    first_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.VIDEO,
        path="video1.mp4",
        created_at=datetime.now(),
    )
    second_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.SUBTITLE,
        path="audio1.mp3",
        created_at=datetime.now(),
    )
    files = [first_file, second_file]
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    mock_params = TaskVideoJoiningParamsDTO()

    # Act
    await usecase.process_video_joining(task_id=task_id, files=files, params=mock_params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.VIDEO_JOINING
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.VIDEO_JOINING
    assert "has wrong type" in second_message.msg
    assert second_message.result is None


async def test_process_join_video_ok() -> None:
    # Arrange
    task_id = uuid.uuid4()
    first_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.VIDEO,
        path="video1.mp4",
        created_at=datetime.now(),
    )
    second_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.VIDEO,
        path="video2.mp4",
        created_at=datetime.now(),
    )
    files = [first_file, second_file]
    video_processor = MagicMock()
    video_processor.process_join.return_value = VideoProcessingResultDTO(
        content=b"joined",
        fmt=VideoFormat.MP4,
    )
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(side_effect=[b"video1", b"video2"])
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    mock_params = TaskVideoJoiningParamsDTO()

    # Act
    await usecase.process_video_joining(task_id=task_id, files=files, params=mock_params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.VIDEO_JOINING
    assert second_message.status == enums.TaskStatus.SUCCESS
    assert second_message.type == enums.TaskType.VIDEO_JOINING
    assert second_message.result is not None
    assert isinstance(second_message.result, schemas.TaskVideoJoiningResultSchema)
    assert second_message.result.video_path.startswith(f"result/{task_id}/")
    file_storage.download.assert_any_await("video1.mp4")
    file_storage.download.assert_any_await("video2.mp4")
    assert file_storage.upload.await_count == 1
    upload_kwargs = file_storage.upload.await_args.kwargs
    assert upload_kwargs["ttl_seconds"] == 172800
    assert upload_kwargs["path"].startswith(f"result/{task_id}/")
    video_processor.process_join.assert_called_once_with(
        task_id=task_id,
        main_video_bytes=b"video1",
        join_video_bytes=b"video2",
    )


async def test_process_join_video_processor_error() -> None:
    # Arrange
    task_id = uuid.uuid4()
    first_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.VIDEO,
        path="video1.mp4",
        created_at=datetime.now(),
    )
    second_file = schemas.FileProcessingSchema(
        id=uuid.uuid4(),
        typeof=enums.FileType.VIDEO,
        path="video2.mp4",
        created_at=datetime.now(),
    )
    files = [first_file, second_file]
    video_processor = MagicMock()
    video_processor.process_join.side_effect = RuntimeError("join error")
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(side_effect=[b"video1", b"video2"])
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    mock_params = TaskVideoJoiningParamsDTO()

    # Act
    await usecase.process_video_joining(task_id=task_id, files=files, params=mock_params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.VIDEO_JOINING
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.type == enums.TaskType.VIDEO_JOINING
    assert second_message.msg == "Task processing error"
    assert second_message.result is None


async def test_process_join_video_requires_at_least_two_files() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video1.mp4",
            created_at=datetime.now(),
        )
    ]
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_video_joining(
        task_id=task_id,
        files=files,
        params=TaskVideoJoiningParamsDTO(),
    )

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.msg == "At least two video files are required for joining task"
    file_storage.download.assert_not_called()
    video_processor.process_join.assert_not_called()


async def test_process_video_cutting_success_notifies_and_processes() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files = [
        schemas.FileProcessingSchema(
            id=uuid.uuid4(),
            typeof=enums.FileType.VIDEO,
            path="video.mp4",
            created_at=datetime.now(),
        )
    ]
    params = TaskVideoCuttingParamsDTO(start_seconds=1.0, end_seconds=3.0)
    video_processor = MagicMock()
    video_processor.process_cutting.return_value = VideoProcessingResultDTO(
        content=b"cut",
        fmt=VideoFormat.MP4,
    )
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    file_storage.download = AsyncMock(return_value=b"video")
    file_storage.upload = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_video_cutting(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    first_message = task_notifier.notify.await_args_list[0].kwargs["message"]
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert first_message.status == enums.TaskStatus.PROCESSING
    assert first_message.type == enums.TaskType.VIDEO_CUTTING
    assert second_message.status == enums.TaskStatus.SUCCESS
    assert second_message.type == enums.TaskType.VIDEO_CUTTING
    assert second_message.result is not None
    assert second_message.result.video_path.startswith(f"result/{task_id}/")
    file_storage.download.assert_awaited_once_with("video.mp4")
    video_processor.process_cutting.assert_called_once_with(
        task_id=task_id,
        video=b"video",
        params=params,
    )


async def test_process_video_cutting_requires_exactly_one_video_file() -> None:
    # Arrange
    task_id = uuid.uuid4()
    files: list[schemas.FileProcessingSchema] = []
    params = TaskVideoCuttingParamsDTO(start_seconds=0, end_seconds=1)
    video_processor = MagicMock()
    task_notifier = AsyncMock()
    file_storage = AsyncMock()
    usecase = ProcessingUsecaseV2(
        video_processor=video_processor,
        task_notifier=task_notifier,
        file_storage=file_storage,
        upload_dir_name="result",
        upload_file_ttl=172800,
    )

    # Act
    await usecase.process_video_cutting(task_id=task_id, files=files, params=params)

    # Assert
    assert task_notifier.notify.await_count == 2
    second_message = task_notifier.notify.await_args_list[1].kwargs["message"]
    assert second_message.status == enums.TaskStatus.ERROR
    assert second_message.msg == "VIDEO_CUTTING task requires exactly one video file"
    file_storage.download.assert_not_called()
    video_processor.process_cutting.assert_not_called()
