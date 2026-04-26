import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime

import uvicorn
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from dishka.integrations.fastapi import setup_dishka as fastapi_setup_dishka
from dishka_faststream import setup_dishka as faststream_setup_dishka
from fastapi import FastAPI
from logs import configure_logging, configure_uvicorn, get_logger
from rmqlib import RMQBroker
from s3lib.proto import S3StorageProto

from manager.application.usecases import (
    FileAnalysisSendProcessingUsecase,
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
        send_file_analysis_usecase = await container.get(
            FileAnalysisSendProcessingUsecase
        )
        send_result_usecase = await container.get(TaskSendResultTelegramUsecase)
        scheduler.add_job(
            send_processing_usecase.execute,
            trigger=IntervalTrigger(
                seconds=application_config.TASK_SEND_PROCESSING_INTERVAL_SECONDS
            ),
            max_instances=1,
            next_run_time=datetime.now(),
        )
        scheduler.add_job(
            send_file_analysis_usecase.execute,
            trigger=IntervalTrigger(
                seconds=application_config.FILE_ANALYSIS_SEND_PROCESSING_INTERVAL_SECONDS
            ),
            max_instances=1,
            next_run_time=datetime.now(),
        )
        scheduler.add_job(
            send_result_usecase.execute,
            trigger=IntervalTrigger(
                seconds=application_config.TASK_SEND_RESULT_INTERVAL_SECONDS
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


if __name__ == "__main__":
    logger = configure_logging()  # type: ignore[assignment]
    configure_uvicorn()
    uvicorn.run(
        "manager.main:create_app",
        factory=True,
        host=application_config.SERVICE_HOST,
        port=application_config.SERVICE_PORT,
        log_config=None,
        access_log=True,
        use_colors=False,
        workers=1,
    )
