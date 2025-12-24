import logging

import uvloop
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from logs import configure_logging
from structlog import get_logger

from tgbot.config import ApplicationConfig
from tgbot.container import build_container
from tgbot.presentation import router

logger = get_logger()
logging.getLogger("asyncio").setLevel(logging.ERROR)

application_config = ApplicationConfig()


def create_dispatcher() -> Dispatcher:
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.include_router(router)
    return dp


async def main() -> None:
    logger = configure_logging()
    logger.info(
        "Starting %s-%s service",
        application_config.SERVICE_NAME,
        application_config.SERVICE_VERSION,
    )
    container = build_container()

    bot = Bot(
        token=application_config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = create_dispatcher()
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await container.close()
        logger.info(
            "Shutdown %s-%s service",
            application_config.SERVICE_NAME,
            application_config.SERVICE_VERSION,
        )


if __name__ == "__main__":
    uvloop.run(main())
