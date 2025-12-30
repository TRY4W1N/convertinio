from uuid import UUID

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from common.domain.enums import TaskType
from dishka import AsyncContainer
from structlog import get_logger

from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase
from tgbot.infrastructure.manager_client import (
    ManagerClientUserAlreadyExistsError,
)
from tgbot.presentation import messages

router = Router()
logger = get_logger()


class SubtitlingStates(StatesGroup):
    waiting_video = State()
    waiting_subtitles = State()
    confirm = State()


def _task_type_keyboard() -> ReplyKeyboardMarkup:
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


def _confirm_keyboard() -> ReplyKeyboardMarkup:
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


def _menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=messages.MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def _user_id(message: Message) -> int:
    if message.from_user is None:
        raise ValueError("Message wait from user")
    return message.from_user.id


def _username(message: Message) -> str:
    if message.from_user is None:
        raise ValueError("Message wait from user")
    user = message.from_user
    return user.username or user.full_name


@router.message(CommandStart())
async def start_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    await state.clear()
    user_id = _user_id(message)
    username = _username(message)
    usecase = await container.get(RegisterTelegramUsecase)
    try:
        await usecase.register(user_id, username)
    except ManagerClientUserAlreadyExistsError:
        await message.answer(
            messages.ALREADY_REGISTERED_TEXT,
            reply_markup=_task_type_keyboard(),
        )
        return
    except Exception:
        logger.exception("Failed to register telegram user", user_id=user_id)
    await message.answer(
        messages.GREETING_TEXT,
        reply_markup=_task_type_keyboard(),
    )


@router.message(Command("menu"))
@router.message(F.text == messages.MENU_TEXT)
async def menu_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        messages.GREETING_TEXT,
        reply_markup=_task_type_keyboard(),
    )


@router.message(F.text.in_(messages.task_type_labels()))
async def task_type_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    task_type = messages.task_type_from_label(message.text or "")
    if task_type != TaskType.SUBTITLING:
        await message.answer(
            messages.ONLY_SUBTITLING_TEXT,
            reply_markup=_task_type_keyboard(),
        )
        return

    user_id = _user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        task_id = await usecase.create_task(user_id)
    except Exception:
        logger.exception("Failed to create task")
        await message.answer(messages.TASK_CREATE_ERROR_TEXT)
        return
    await state.update_data(task_id=task_id)
    await state.set_state(SubtitlingStates.waiting_video)
    await message.answer(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=_menu_keyboard(),
    )


@router.message(SubtitlingStates.waiting_video)
async def subtitling_video_handler(
    message: Message,
    state: FSMContext,
) -> None:
    video = message.video
    document = message.document
    document_is_video = (
        document is not None
        and document.mime_type is not None
        and document.mime_type.startswith("video/")
    )
    if video is None:
        if document is None or not document_is_video:
            await message.answer(messages.VIDEO_REQUIRED_TEXT)
            return
        file_id = document.file_id
        file_name = document.file_name or "video"
    else:
        file_id = video.file_id
        file_name = video.file_name or "video"

    await state.update_data(video_file_id=file_id, video_file_name=file_name)
    await state.set_state(SubtitlingStates.waiting_subtitles)
    await message.answer(
        messages.SUBTITLES_REQUEST_TEXT,
        reply_markup=_menu_keyboard(),
    )


@router.message(SubtitlingStates.waiting_subtitles)
async def subtitling_subtitles_handler(
    message: Message,
    state: FSMContext,
) -> None:
    document = message.document
    if document is None or document.file_name is None:
        await message.answer(messages.SUBTITLES_REQUIRED_TEXT)
        return

    if not document.file_name.lower().endswith(".srt"):
        await message.answer(messages.SUBTITLES_INVALID_TEXT)
        return

    await state.update_data(
        subtitle_file_id=document.file_id,
        subtitle_file_name=document.file_name,
    )
    await state.set_state(SubtitlingStates.confirm)
    data = await state.get_data()
    await message.answer(
        f"{messages.CONFIRM_TEXT}\n"
        f"Видео: {data.get('video_file_name')}\n"
        f"Субтитры: {data.get('subtitle_file_name')}\n\n"
        f"{messages.SEND_CONFIRM_TEXT}",
        reply_markup=_confirm_keyboard(),
    )


@router.message(SubtitlingStates.confirm, F.text == messages.SEND_TASK_LABEL)
async def subtitling_confirm_send_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        await message.answer(messages.TASK_ID_MISSING_TEXT)
        await state.clear()
        await message.answer(messages.GREETING_TEXT, reply_markup=_task_type_keyboard())
        return
    video_file_id = data.get("video_file_id")
    subtitle_file_id = data.get("subtitle_file_id")
    if not isinstance(video_file_id, str) or not isinstance(subtitle_file_id, str):
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        await state.clear()
        await message.answer(messages.GREETING_TEXT, reply_markup=_task_type_keyboard())
        return

    user_id = _user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        await usecase.upload_telegram_files(
            task_id,
            user_id,
            video_file_id,
            subtitle_file_id,
        )
        await usecase.mark_ready(task_id, user_id)
    except Exception:
        logger.exception("Failed to send files or mark task ready", task_id=task_id)
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        return
    await state.clear()
    await message.answer(
        messages.TASK_SENT_TEXT,
        reply_markup=_task_type_keyboard(),
    )


@router.message(SubtitlingStates.confirm, F.text == messages.CANCEL_TASK_LABEL)
async def subtitling_confirm_cancel_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        await message.answer(messages.TASK_ID_MISSING_TEXT)
        await state.clear()
        await message.answer(messages.GREETING_TEXT, reply_markup=_task_type_keyboard())
        return

    user_id = _user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        await usecase.mark_reject(task_id, user_id)
    except Exception:
        logger.exception("Failed to mark task reject", task_id=task_id)
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        return
    await state.clear()
    await message.answer(
        messages.TASK_CANCELED_TEXT,
        reply_markup=_task_type_keyboard(),
    )
