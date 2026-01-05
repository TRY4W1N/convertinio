from aiogram import Router
from aiogram.types import Message

from tgbot.presentation import messages

router = Router()


@router.message()
async def fallback_message_handler(message: Message) -> None:
    await message.answer(messages.UNKNOWN_MESSAGE_TEXT)
