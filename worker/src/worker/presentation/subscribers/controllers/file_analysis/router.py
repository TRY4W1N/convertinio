from typing import Any

from common.application import schemas
from common.broker import QUEUE_FILE_ANALYSIS_PROCESSING, ROOT_EXCHANGE
from dishka_faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from logs import bind_context_value, clear_log_context, get_logger
from pydantic import ValidationError

from worker.application.usecases import FileAnalysisUsecase

logger = get_logger()
file_analysis_router = RabbitRouter()


@file_analysis_router.subscriber(
    QUEUE_FILE_ANALYSIS_PROCESSING,
    ROOT_EXCHANGE,
    ack_policy=AckPolicy.REJECT_ON_ERROR,
)
@inject
async def file_analysis_handler(
    payload: dict[str, Any],
    uc: FromDishka[FileAnalysisUsecase],
) -> None:
    await _handle_file_analysis_payload(payload=payload, uc=uc)


async def _handle_file_analysis_payload(
    payload: dict[str, Any],
    uc: FileAnalysisUsecase,
) -> None:
    try:
        obj = schemas.FileAnalysisProcessingSchema(**payload)
    except ValidationError as e:
        logger.error(
            "Failed to parse message on file analysis handler:\n%s",
            e,
            payload=payload,
        )
        return

    bind_context_value("task_id", obj.task_id)
    bind_context_value("file_id", obj.file_id)
    try:
        await uc.execute(obj=obj)
    finally:
        clear_log_context("task_id")
        clear_log_context("file_id")
