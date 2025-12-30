from aiogram import Router
from aiogram.types import ErrorEvent
from structlog import get_logger

from tgbot.infrastructure.manager_client import ManagerClientUnauthorizedError
from tgbot.presentation import messages
from tgbot.presentation.helpers import message_from_update

router = Router()
logger = get_logger()


@router.errors()
async def manager_unauthorized_error_handler(event: ErrorEvent) -> bool:
    if not isinstance(event.exception, ManagerClientUnauthorizedError):
        return False
    message = message_from_update(event.update)
    if message is None:
        logger.warning(
            "Manager unauthorized error without message update",
            update_type=type(event.update).__name__,
        )
        return True
    await message.answer(messages.UNAUTHORIZED_TEXT)
    return True
