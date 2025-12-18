import logging
from typing import Any

from common.application import schemas
from common.broker import QUEUE_TASK_PROCESSING, ROOT_EXCHANGE
from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from pydantic import ValidationError
from structlog import get_logger

from worker.src.worker.application.usecases import ProcessingUsecase

logger: logging.Logger = get_logger()
processing_router = RabbitRouter()


@processing_router.subscriber(
    QUEUE_TASK_PROCESSING, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def processing_handler(
    payload: dict[str, Any],
    uc: FromDishka[ProcessingUsecase],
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

    await uc.execute(obj=obj)
