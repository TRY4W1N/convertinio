import uuid
from datetime import datetime
from unittest.mock import AsyncMock

from common.application import schemas, types
from common.domain import enums
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
)
from common.domain.enums import CompressLevel, VideoFormat

from worker.presentation.subscribers.controllers.processing.router import (
    _handler_for_task,
)


def _build_processing_schema(
    *,
    task_type: enums.TaskType,
    params: types.ParamMap,
) -> schemas.TaskProcessingSchema:
    return schemas.TaskProcessingSchema(
        id=uuid.uuid4(),
        type=task_type,
        params=params,
        files=[
            schemas.FileProcessingSchema(
                id=uuid.uuid4(),
                typeof=enums.FileType.VIDEO,
                path="video.mp4",
                created_at=datetime.now(),
            )
        ],
    )


async def test_handler_for_task_builds_subtitling_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.SUBTITLING,
        params={"font_size": 24},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.process_subtitling.assert_awaited_once()
    params = uc.process_subtitling.await_args.kwargs["params"]
    assert params == TaskSubtitlingParamsDTO(font_size=24)


async def test_handler_for_task_rejects_invalid_subtitling_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.SUBTITLING,
        params={"font_size": 0},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.notify_invalid_task_params.assert_awaited_once_with(
        task_id=obj.id,
        task_type=enums.TaskType.SUBTITLING,
        msg="font_size must be between 1 and 100",
    )


async def test_handler_for_task_builds_compression_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.COMPRESSION,
        params={"level": "STRONG"},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.process_compression.assert_awaited_once()
    params = uc.process_compression.await_args.kwargs["params"]
    assert params == TaskCompressionParamsDTO(level=CompressLevel.STRONG)


async def test_handler_for_task_rejects_invalid_compression_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.COMPRESSION,
        params={"level": "BROKEN"},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.notify_invalid_task_params.assert_awaited_once_with(
        task_id=obj.id,
        task_type=enums.TaskType.COMPRESSION,
        msg="Invalid `level` param for compression task",
    )


async def test_handler_for_task_builds_convertation_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.CONVERTATION,
        params={"to_format": "mkv"},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.process_convertation.assert_awaited_once()
    params = uc.process_convertation.await_args.kwargs["params"]
    assert params == TaskConvertationParamsDTO(to_format=VideoFormat.MKV)


async def test_handler_for_task_rejects_joining_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.VIDEO_JOINING,
        params={"video_list": ["a", "b"]},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.notify_invalid_task_params.assert_awaited_once_with(
        task_id=obj.id,
        task_type=enums.TaskType.VIDEO_JOINING,
        msg="VIDEO_JOINING task does not accept params",
    )


async def test_handler_for_task_builds_cutting_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.VIDEO_CUTTING,
        params={"start_seconds": 1, "end_seconds": 3.26},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.process_video_cutting.assert_awaited_once()
    params = uc.process_video_cutting.await_args.kwargs["params"]
    assert params == TaskVideoCuttingParamsDTO(
        start_seconds=1.0,
        end_seconds=3.3,
    )
    assert uc.process_video_cutting.await_args.kwargs["files"] == obj.files


async def test_handler_for_task_rejects_invalid_cutting_params() -> None:
    uc = AsyncMock()
    obj = _build_processing_schema(
        task_type=enums.TaskType.VIDEO_CUTTING,
        params={"start_seconds": 2, "end_seconds": 1},
    )

    handler = _handler_for_task(uc, obj)

    assert handler is not None
    await handler()
    uc.notify_invalid_task_params.assert_awaited_once_with(
        task_id=obj.id,
        task_type=enums.TaskType.VIDEO_CUTTING,
        msg="end_seconds must be greater than start_seconds",
    )
