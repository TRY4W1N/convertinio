from tgbot.presentation.handlers.compression import router as compression_router
from tgbot.presentation.handlers.convertation import router as convertation_router
from tgbot.presentation.handlers.fallback import router as fallback_router
from tgbot.presentation.handlers.join import router as join_router
from tgbot.presentation.handlers.start import router as start_router
from tgbot.presentation.handlers.subtitling import router as subtitling_router

__all__ = [
    "start_router",
    "subtitling_router",
    "compression_router",
    "convertation_router",
    "join_router",
    "fallback_router",
]
