from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from dishka.integrations.fastapi import setup_dishka as fastapi_setup_dishka
from dishka.integrations.faststream import setup_dishka as faststream_setup_dishka
from fastapi import FastAPI
from logs import configure_logging
from rmqlib import RMQBroker
from structlog import get_logger

from manager.config import ApplicationConfig
from manager.container import build_container
from manager.presentation import create_fastapi, subscribers_router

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

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        broker = await container.get(RMQBroker)
        broker.add_subscriber_routes(subscribers_router)
        faststream_setup_dishka(container=container, broker=broker.orig_broker())
        await broker.start()
        await broker.setup()
        yield
        await broker.stop()

    app = create_fastapi(config=application_config, lifespan=lifespan)
    fastapi_setup_dishka(container=container, app=app)
    return app
