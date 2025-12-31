import logging
from collections.abc import Awaitable, Callable
from typing import Any

from common.application import schemas
from common.broker import QUEUE_TASK_PROCESSING, ROOT_EXCHANGE
from common.domain.enums import TaskType
from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from pydantic import ValidationError
from structlog import get_logger

from worker.application.usecases import ProcessingUsecaseV2
from worker.domain.const.task_params import (
    DEFAULT_COMPRESSION_LEVEL,
    DEFAULT_CONVERTATION_FORMAT,
    DEFAULT_SUBTITLE_FONT_SIZE,
)
from worker.domain.dto.task_v2 import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
    TaskVideoJoiningParamsDTO,
)
from worker.domain.enum.task import CompressLevel, VideoFormat

logger: logging.Logger = get_logger()
processing_router = RabbitRouter()


@processing_router.subscriber(
    QUEUE_TASK_PROCESSING, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def processing_handler(
    payload: dict[str, Any],
    uc: FromDishka[ProcessingUsecaseV2],
) -> None:
    try:
        obj = schemas.TaskTransferSchema(**payload)
    except ValidationError as e:
        logger.error(
            "Failed to parse message on processing handler:\n%s",
            e,
            extra={"payload": payload},
        )
        return

    handler = _handler_for_task(uc, obj)
    if handler is None:
        return
    await handler()


def _handler_for_task(
    uc: ProcessingUsecaseV2,
    obj: schemas.TaskTransferSchema,
) -> Callable[[], Awaitable[None]] | None:
    match obj.type:
        case TaskType.SUBTITLING:
            font_size = obj.params.get("font_size")
            if not isinstance(font_size, int):
                font_size = DEFAULT_SUBTITLE_FONT_SIZE
            params = TaskSubtitlingParamsDTO(font_size=font_size)
            return lambda: uc.process_subtitling(
                task_id=obj.id,
                files=obj.files,
                params=params,
            )
        case TaskType.COMPRESSION:
            raw_level = obj.params.get("level")
            level: CompressLevel | None = None
            if isinstance(raw_level, CompressLevel):
                level = raw_level
            elif isinstance(raw_level, str):
                normalized_level = raw_level.upper()
                level = CompressLevel.__members__.get(normalized_level)
            if level is None:
                level = DEFAULT_COMPRESSION_LEVEL
            return lambda: uc.process_compression(
                task_id=obj.id,
                files=obj.files,
                params=TaskCompressionParamsDTO(level=level),
            )
        case TaskType.CONVERTATION:
            raw_format = obj.params.get("to_format")
            to_format: VideoFormat | None = None
            if isinstance(raw_format, VideoFormat):
                to_format = raw_format
            elif isinstance(raw_format, str):
                normalized_format = raw_format.lower()
                try:
                    to_format = VideoFormat(normalized_format)
                except ValueError:
                    to_format = None
            if to_format is None:
                to_format = DEFAULT_CONVERTATION_FORMAT
            return lambda: uc.process_convertation(
                task_id=obj.id,
                files=obj.files,
                params=TaskConvertationParamsDTO(to_format=to_format),
            )
        case TaskType.VIDEO_JOINING:
            return lambda: uc.process_video_joining(
                task_id=obj.id,
                params=TaskVideoJoiningParamsDTO(),
            )
        case TaskType.VIDEO_CUTTING:
            return lambda: uc.process_video_cutting(
                task_id=obj.id,
                params=TaskVideoCuttingParamsDTO(),
            )
        case _:
            logger.warning(
                "Unsupported task type for processing",
                extra={"task_id": str(obj.id), "task_type": obj.type.name},
            )
            return None
