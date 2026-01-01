from typing import Any

from common.application import schemas
from common.broker import QUEUE_TASK_NOTIFY, ROOT_EXCHANGE
from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from logs import bind_context_value, clear_log_context, get_logger
from pydantic import ValidationError

from manager.application.usecases import TaskNotifyHandleUsecase

logger = get_logger()
notify_router = RabbitRouter()


@notify_router.subscriber(
    QUEUE_TASK_NOTIFY, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def notify_handler(
    payload: dict[str, Any],
    uc: FromDishka[TaskNotifyHandleUsecase],
) -> None:
    try:
        obj = schemas.TaskNotifyResult(**payload)
    except ValidationError as e:
        logger.error(
            "Failed to parse message on notify handler:\n%s",
            e,
            payload=payload,
        )
        return
    bind_context_value("task_id", obj.id)
    try:
        await uc.execute(obj=obj)
    finally:
        clear_log_context("task_id")
