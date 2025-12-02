from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from logs import configure_logging
from rmq.config import RMQConfig
from rmq.exchange import ROOT_EXCHANGE
from rmq.func import setup_queues
from structlog import get_logger

from manager.config import ApplicationConfig
from manager.container import build_container
from manager.presentation import create_broker, create_fastapi
from manager.presentation.broker.queue import QUEUE_TASK_NOTIFY

logger = get_logger()


def create_app() -> FastAPI:
    logger = configure_logging()
    application_config = ApplicationConfig()
    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )

    container = build_container()

    broker_config = RMQConfig()
    broker = create_broker(config=broker_config, container=container)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await broker.start()
        await broker.declare_exchange(ROOT_EXCHANGE)
        await setup_queues(QUEUE_TASK_NOTIFY, broker=broker)
        yield
        await broker.stop()

    app = create_fastapi(
        config=application_config, container=container, lifespan=lifespan
    )
    return app
