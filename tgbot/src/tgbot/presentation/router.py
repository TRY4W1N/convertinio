from aiogram import Router

from tgbot.presentation.error_handlers import router as error_router
from tgbot.presentation.handlers import (
    compression_router,
    convertation_router,
    fallback_router,
    join_router,
    start_router,
    subtitling_router,
)

router = Router()
router.include_router(error_router)
router.include_router(start_router)
router.include_router(subtitling_router)
router.include_router(compression_router)
router.include_router(convertation_router)
router.include_router(join_router)
router.include_router(fallback_router)
