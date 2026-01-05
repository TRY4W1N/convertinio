import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from dishka.integrations.fastapi import setup_dishka as fastapi_setup_dishka
from dishka.integrations.faststream import setup_dishka as faststream_setup_dishka
from fastapi import FastAPI
from granian import Granian
from granian.constants import Interfaces
from granian.log import LogLevels
from logs import GRANIAN_LOG_FORMAT, configure_granian, configure_logging, get_logger
from rmqlib import RMQBroker
from s3lib.proto import S3StorageProto

from manager.application.usecases import (
    TaskSendProcessingUsecase,
    TaskSendResultTelegramUsecase,
)
from manager.config import ApplicationConfig
from manager.container import build_container
from manager.presentation import create_fastapi, subscribers_router

logger = get_logger()
logging.getLogger("aiohttp_retry").setLevel(logging.ERROR)
logging.getLogger("aiormq").setLevel(logging.ERROR)
logging.getLogger("aio_pika").setLevel(logging.ERROR)
logging.getLogger("python_multipart").setLevel(logging.ERROR)
logging.getLogger("asyncio").setLevel(logging.ERROR)
logging.getLogger("apscheduler").setLevel(logging.ERROR)

application_config = ApplicationConfig()


def create_app() -> FastAPI:
    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )
    container = build_container()
    scheduler = AsyncIOScheduler()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Broker setup
        broker = await container.get(RMQBroker)
        broker.add_subscriber_routes(subscribers_router)
        faststream_setup_dishka(container=container, broker=broker.orig_broker())

        # Scheduler setup
        send_processing_usecase = await container.get(TaskSendProcessingUsecase)
        send_result_usecase = await container.get(TaskSendResultTelegramUsecase)
        scheduler.add_job(
            send_processing_usecase.execute,
            trigger=CronTrigger.from_crontab(
                application_config.TASK_SEND_PROCESSING_CRONTAB
            ),
            max_instances=1,
            next_run_time=datetime.now(),
        )
        scheduler.add_job(
            send_result_usecase.execute,
            trigger=CronTrigger.from_crontab(
                application_config.TASK_SEND_RESULT_CRONTAB
            ),
            max_instances=1,
            next_run_time=datetime.now(),
        )

        # Start
        scheduler.start()
        await broker.start()
        await broker.setup()
        file_storage = await container.get(S3StorageProto)
        await file_storage.create_bucket()

        yield

        # Shutdown
        scheduler.shutdown()
        await broker.stop()
        await container.close()

    app = create_fastapi(config=application_config, lifespan=lifespan)
    fastapi_setup_dishka(container=container, app=app)
    return app


def on_shutdown() -> None:
    logger.info(
        "Shutdown %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )


if __name__ == "__main__":
    logger = configure_logging()  # type: ignore[assignment]
    configure_granian("manager")

    server = Granian(
        "manager.main:create_app",
        interface=Interfaces.ASGI,
        factory=True,
        address=application_config.SERVICE_HOST,
        port=application_config.SERVICE_PORT,
        workers=1,
        log_level=LogLevels.info,
        log_access=True,
        log_access_format=GRANIAN_LOG_FORMAT,
    )
    server.on_shutdown(on_shutdown)
    server.serve()
