from dishka import AsyncContainer
from dishka.integrations import faststream
from faststream.rabbit import RabbitBroker
from rmq import make_broker
from rmq.config import RMQConfig
from structlog import get_logger

from manager.presentation.broker.controllers import notify_router

logger = get_logger()


def create_broker(config: RMQConfig, container: AsyncContainer) -> RabbitBroker:
    broker = make_broker(logger=logger, config=config)
    broker.include_router(notify_router)
    faststream.setup_dishka(container=container, broker=broker)
    return broker
