from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dishka.integrations.fastapi import setup_dishka as fastapi_setup_dishka
from dishka.integrations.faststream import setup_dishka as faststream_setup_dishka
from fastapi import FastAPI
from logs import configure_logging
from rmq.exchange import ROOT_EXCHANGE
from rmq.func import setup_queues
from structlog import get_logger

from manager.config import ApplicationConfig
from manager.container import build_container
from manager.infrastructure.broker.queue import QUEUE_TASK_ABOBA, QUEUE_TASK_NOTIFY
from manager.presentation import create_broker, create_fastapi

logger = get_logger()


def create_app() -> FastAPI:
    logger = configure_logging()
    application_config = ApplicationConfig()
    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )
    broker = create_broker()
    container = build_container(broker=broker)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        await broker.start()
        await broker.declare_exchange(ROOT_EXCHANGE)
        await setup_queues(QUEUE_TASK_NOTIFY, QUEUE_TASK_ABOBA, broker=broker)
        yield
        await broker.stop()

    app = create_fastapi(config=application_config, lifespan=lifespan)

    faststream_setup_dishka(container=container, broker=broker)
    fastapi_setup_dishka(container=container, app=app)
    return app
