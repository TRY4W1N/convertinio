from aiogram.types import Message, Update


def message_from_update(update: Update) -> Message | None:
    if update.message is not None:
        return update.message
    if update.callback_query is not None:
        message = update.callback_query.message
        if isinstance(message, Message):
            return message
    return None


def user_id(message: Message) -> int:
    if message.from_user is None:
        raise ValueError("Message wait from user")
    return message.from_user.id


def username(message: Message) -> str:
    if message.from_user is None:
        raise ValueError("Message wait from user")
    user = message.from_user
    return user.username or user.full_name
