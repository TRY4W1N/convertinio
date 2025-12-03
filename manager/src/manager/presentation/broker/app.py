from faststream.rabbit import RabbitBroker
from rmq import make_broker
from rmq.config import RMQConfig
from structlog import get_logger

from manager.presentation.broker.router import notify_router

logger = get_logger()


def create_broker() -> RabbitBroker:
    config = RMQConfig()
    broker = make_broker(logger=logger, config=config)
    broker.include_router(notify_router)
    return broker
