import asyncio

import uvloop
from logs import configure_logging
from structlog import get_logger

from worker.config import ApplicationConfig

logger = get_logger()

application_config = ApplicationConfig()


async def main() -> None:
    logger = configure_logging()

    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )

    try:
        # Just emit work
        while True:
            logger.info("In work...", custom_var=1337)
            await asyncio.sleep(5)
    except asyncio.CancelledError:
        logger.info("Stop by cancelled error (Ctrl+C)")
    except RuntimeError as error:
        logger.exception("Runtime error. %s", error)
    except Exception as error:
        logger.exception("Undefined error. %s", error)
    finally:
        logger.info(
            "Shutdown %s-%s service",
            application_config.SERVICE_NAME,
            application_config.SERVICE_VERSION,
        )


if __name__ == "__main__":
    uvloop.install()
    asyncio.run(main())
