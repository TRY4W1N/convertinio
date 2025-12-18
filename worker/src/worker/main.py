import logging

import uvloop
from dishka.integrations.faststream import setup_dishka
from faststream import FastStream
from logs import configure_logging
from rmqlib import RMQBroker
from structlog import get_logger

from worker.src.worker.config import ApplicationConfig
from worker.src.worker.container import build_container
from worker.src.worker.presentation import subscribers_router

logger = get_logger()
logging.getLogger("aiohttp_retry").setLevel(logging.ERROR)
logging.getLogger("aiormq").setLevel(logging.ERROR)
logging.getLogger("aio_pika").setLevel(logging.ERROR)
logging.getLogger("asyncio").setLevel(logging.ERROR)

application_config = ApplicationConfig()


async def main() -> None:
    logger = configure_logging()
    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )
    container = build_container()

    broker = await container.get(RMQBroker)
    broker.add_subscriber_routes(subscribers_router)
    setup_dishka(container=container, broker=broker.orig_broker())
    await broker.start()
    await broker.setup()

    app = FastStream(broker.orig_broker(), logger=logger)
    try:
        await app.run()
    except Exception as err:
        logger.error(
            "Unhanded error: %s",
            err,
        )
    finally:
        await app.stop()
        logger.info(
            "Shutdown %s-%s service",
            application_config.SERVICE_NAME,
            application_config.SERVICE_VERSION,
        )


if __name__ == "__main__":
    uvloop.run(main())
