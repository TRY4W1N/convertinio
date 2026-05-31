import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from common.application import schemas
from common.broker import QUEUE_TASK_PROCESSING, ROOT_EXCHANGE
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
    TaskVideoJoiningParamsDTO,
)
from common.domain.enums import CompressLevel, TaskType, VideoFormat
from dishka_faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from logs import bind_context_value, clear_log_context, get_logger
from pydantic import ValidationError

from worker.application.usecases import ProcessingUsecaseV2

logger = get_logger()
processing_router = RabbitRouter()


@processing_router.subscriber(
    QUEUE_TASK_PROCESSING, ROOT_EXCHANGE, ack_policy=AckPolicy.ACK_FIRST
)
@inject
async def processing_handler(
    payload: dict[str, Any],
    uc: FromDishka[ProcessingUsecaseV2],
) -> None:
    try:
        obj = schemas.TaskProcessingSchema(**payload)
    except ValidationError as e:
        logger.error(
            "Failed to parse message on processing handler:\n%s",
            e,
            payload=payload,
        )
        return

    bind_context_value("task_id", obj.id)
    try:
        handler = _handler_for_task(uc, obj)
        if handler is None:
            return
        await handler()
    except asyncio.CancelledError:
        logger.exception(
            "Processing handler cancelled",
            task_id=str(obj.id),
            task_type=obj.type.name,
        )
        raise
    finally:
        clear_log_context("task_id")


def _handler_for_task(
    uc: ProcessingUsecaseV2,
    obj: schemas.TaskProcessingSchema,
) -> Callable[[], Awaitable[None]] | None:
    match obj.type:
        case TaskType.SUBTITLING:
            try:
                subtitling_params = _build_subtitling_params(obj.params)
            except (TypeError, ValueError) as exc:
                return _invalid_params_handler(uc, obj, str(exc))
            return lambda: uc.process_subtitling(
                task_id=obj.id,
                files=obj.files,
                params=subtitling_params,
            )
        case TaskType.COMPRESSION:
            try:
                compression_params = _build_compression_params(obj.params)
            except (TypeError, ValueError) as exc:
                return _invalid_params_handler(uc, obj, str(exc))
            return lambda: uc.process_compression(
                task_id=obj.id,
                files=obj.files,
                params=compression_params,
            )
        case TaskType.CONVERTATION:
            try:
                convertation_params = _build_convertation_params(obj.params)
            except (TypeError, ValueError) as exc:
                return _invalid_params_handler(uc, obj, str(exc))
            return lambda: uc.process_convertation(
                task_id=obj.id,
                files=obj.files,
                params=convertation_params,
            )
        case TaskType.VIDEO_JOINING:
            if obj.params:
                return _invalid_params_handler(
                    uc,
                    obj,
                    "VIDEO_JOINING task does not accept params",
                )
            return lambda: uc.process_video_joining(
                task_id=obj.id,
                files=obj.files,
                params=TaskVideoJoiningParamsDTO(),
            )
        case TaskType.VIDEO_CUTTING:
            try:
                cutting_params = _build_cutting_params(obj.params)
            except (TypeError, ValueError) as exc:
                return _invalid_params_handler(uc, obj, str(exc))
            return lambda: uc.process_video_cutting(
                task_id=obj.id,
                files=obj.files,
                params=cutting_params,
            )
        case _:
            logger.warning(
                "Unsupported task type for processing",
                task_id=str(obj.id),
                task_type=obj.type.name,
            )
            return None


def _build_subtitling_params(params: dict[str, Any]) -> TaskSubtitlingParamsDTO:
    font_size = params.get("font_size")
    if font_size is None:
        raise ValueError("Missing `font_size` param for subtitling task")
    return TaskSubtitlingParamsDTO(font_size=font_size)


def _build_compression_params(params: dict[str, Any]) -> TaskCompressionParamsDTO:
    raw_level = params.get("level")
    if raw_level is None:
        raise ValueError("Missing `level` param for compression task")
    if isinstance(raw_level, CompressLevel):
        return TaskCompressionParamsDTO(level=raw_level)
    if isinstance(raw_level, str):
        level = CompressLevel.__members__.get(raw_level.upper())
        if level is not None:
            return TaskCompressionParamsDTO(level=level)
    raise ValueError("Invalid `level` param for compression task")


def _build_convertation_params(params: dict[str, Any]) -> TaskConvertationParamsDTO:
    raw_format = params.get("to_format")
    if raw_format is None:
        raise ValueError("Missing `to_format` param for convertation task")
    if isinstance(raw_format, VideoFormat):
        return TaskConvertationParamsDTO(to_format=raw_format)
    if isinstance(raw_format, str):
        try:
            return TaskConvertationParamsDTO(to_format=VideoFormat(raw_format.lower()))
        except ValueError:
            pass
    raise ValueError("Invalid `to_format` param for convertation task")


def _build_cutting_params(params: dict[str, Any]) -> TaskVideoCuttingParamsDTO:
    start_seconds = params.get("start_seconds")
    end_seconds = params.get("end_seconds")
    if start_seconds is None:
        raise ValueError("Missing `start_seconds` param for cutting task")
    if end_seconds is None:
        raise ValueError("Missing `end_seconds` param for cutting task")
    return TaskVideoCuttingParamsDTO(
        start_seconds=start_seconds,
        end_seconds=end_seconds,
    )


def _invalid_params_handler(
    uc: ProcessingUsecaseV2,
    obj: schemas.TaskProcessingSchema,
    msg: str,
) -> Callable[[], Awaitable[None]]:
    return lambda: uc.notify_invalid_task_params(
        task_id=obj.id,
        task_type=obj.type,
        msg=msg,
    )
