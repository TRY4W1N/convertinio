import asyncio

import uvloop
from logs import configure_logging
from structlog import get_logger

from manager.config import ApplicationConfig

logger = get_logger()


async def main() -> None:
    logger = configure_logging()
    config = ApplicationConfig()
    logger.info("Starting %s-%s service", config.SERVICE_NAME, config.SERVICE_VERSION)
    # Saved just for next work, will be removed!
    # from manager.application.dto.user import UserRegisterDTO
    # from manager.application.usecases.user_register import UserRegisterUsecase
    # from manager.container import build_container
    # container = build_container()
    # usecase = await container.get(UserRegisterUsecase)
    # result = await usecase.execute(UserRegisterDTO(username="shrek", telegram_id=1337))
    # print(result)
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
            "Shutdown %s-%s service", config.SERVICE_NAME, config.SERVICE_VERSION
        )


if __name__ == "__main__":
    uvloop.install()
    asyncio.run(main())
