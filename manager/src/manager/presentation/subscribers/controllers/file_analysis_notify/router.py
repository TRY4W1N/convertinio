from typing import Any

from common.application import schemas
from common.broker import QUEUE_FILE_ANALYSIS_NOTIFY, ROOT_EXCHANGE
from dishka_faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from logs import bind_context_value, clear_log_context, get_logger
from pydantic import ValidationError

from manager.application.usecases import FileAnalysisNotifyHandleUsecase

logger = get_logger()
file_analysis_notify_router = RabbitRouter()


@file_analysis_notify_router.subscriber(
    QUEUE_FILE_ANALYSIS_NOTIFY, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def file_analysis_notify_handler(
    payload: dict[str, Any],
    uc: FromDishka[FileAnalysisNotifyHandleUsecase],
) -> None:
    try:
        obj = schemas.FileAnalysisNotifySchema(**payload)
    except ValidationError as e:
        logger.error(
            "Failed to parse message on file analysis notify handler:\n%s",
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
