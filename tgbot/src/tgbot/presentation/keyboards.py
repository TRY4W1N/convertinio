from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from common.domain.enums import TaskType

from tgbot.presentation import messages


def task_type_keyboard() -> ReplyKeyboardMarkup:
    buttons: list[list[KeyboardButton]] = []
    row: list[KeyboardButton] = []
    for task_type in TaskType:
        label = messages.TASK_TYPE_LABELS.get(task_type, task_type.value)
        row.append(KeyboardButton(text=label))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return ReplyKeyboardMarkup(
        keyboard=buttons,
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def confirm_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=messages.SEND_TASK_LABEL),
                KeyboardButton(text=messages.CANCEL_TASK_LABEL),
            ],
            [KeyboardButton(text=messages.MENU_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=messages.MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
