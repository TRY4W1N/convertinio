import logging
from typing import Any

from common.application import schemas
from common.broker import QUEUE_TASK_NOTIFY, ROOT_EXCHANGE
from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from pydantic import ValidationError
from structlog import get_logger

from manager.application.usecases import TaskNotifyHandleUsecase

logger: logging.Logger = get_logger()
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
            extra={"payload": payload},
        )
        return

    await uc.execute(obj=obj)
