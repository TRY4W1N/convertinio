from functools import lru_cache

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup
from common.domain.enums import CompressLevel, TaskType, VideoFormat

from tgbot.presentation import messages


def _chunk_buttons(items: list[str], size: int) -> list[list[KeyboardButton]]:
    buttons: list[list[KeyboardButton]] = []
    row: list[KeyboardButton] = []
    for item in items:
        row.append(KeyboardButton(text=item))
        if len(row) == size:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return buttons


@lru_cache(maxsize=1)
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


@lru_cache(maxsize=1)
def confirm_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=messages.CANCEL_TASK_LABEL),
                KeyboardButton(text=messages.SEND_TASK_LABEL),
            ],
            [KeyboardButton(text=messages.MENU_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@lru_cache(maxsize=1)
def menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=messages.MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@lru_cache(maxsize=1)
def params_decision_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=messages.PARAMS_CHANGE_TEXT),
                KeyboardButton(text=messages.PARAMS_KEEP_DEFAULT_TEXT),
            ],
            [KeyboardButton(text=messages.MENU_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@lru_cache(maxsize=1)
def compress_level_keyboard() -> ReplyKeyboardMarkup:
    items = [level.name for level in CompressLevel]
    return ReplyKeyboardMarkup(
        keyboard=_chunk_buttons(items, 3) + [[KeyboardButton(text=messages.MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@lru_cache(maxsize=1)
def video_format_keyboard() -> ReplyKeyboardMarkup:
    items = [fmt.value for fmt in VideoFormat]
    return ReplyKeyboardMarkup(
        keyboard=_chunk_buttons(items, 4) + [[KeyboardButton(text=messages.MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@lru_cache(maxsize=1)
def join_video_operator_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=messages.JOIN_MORE_VIDEO_TEXT),
                KeyboardButton(text=messages.SEND_TASK_LABEL),
            ],
            [KeyboardButton(text=messages.MENU_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
