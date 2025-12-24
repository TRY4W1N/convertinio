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

from tgbot.application.usecases.subtitling import SubtitlingUsecase

router = Router()

SEND_TASK_TEXT = "Отправить"
CANCEL_TASK_TEXT = "Отменить"
SEND_TASK_LABEL = f"{SEND_TASK_TEXT} ✅"
CANCEL_TASK_LABEL = f"{CANCEL_TASK_TEXT} ❌"
MENU_TEXT = "Выбрать задачу 🔄"
TASK_TYPE_LABELS: dict[TaskType, str] = {
    TaskType.SUBTITLING: "Субтитры 🎬",
}


class SubtitlingStates(StatesGroup):
    waiting_video = State()
    waiting_subtitles = State()
    confirm = State()


def _task_type_keyboard() -> ReplyKeyboardMarkup:
    buttons: list[list[KeyboardButton]] = []
    row: list[KeyboardButton] = []
    for task_type in TaskType:
        label = TASK_TYPE_LABELS.get(task_type, task_type.value)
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
                KeyboardButton(text=SEND_TASK_LABEL),
                KeyboardButton(text=CANCEL_TASK_LABEL),
            ],
            [KeyboardButton(text=MENU_TEXT)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def _menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=MENU_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Привет! Выбери тип задачи 👇",
        reply_markup=_task_type_keyboard(),
    )


@router.message(Command("menu"))
@router.message(F.text == MENU_TEXT)
async def menu_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Выбери тип задачи 👇",
        reply_markup=_task_type_keyboard(),
    )


@router.message(
    F.text.in_(
        [TASK_TYPE_LABELS.get(task_type, task_type.value) for task_type in TaskType]
    )
)
async def task_type_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    label_to_task_type = {
        TASK_TYPE_LABELS.get(task_type, task_type.value): task_type
        for task_type in TaskType
    }
    task_type = label_to_task_type.get(message.text or "")
    if task_type != TaskType.SUBTITLING:
        await message.answer(
            "Пока поддерживается только «Субтитры».",
            reply_markup=_task_type_keyboard(),
        )
        return

    usecase = await container.get(SubtitlingUsecase)
    task_id = await usecase.create_task()
    await state.update_data(task_id=task_id)
    await state.set_state(SubtitlingStates.waiting_video)
    await message.answer(
        "Отправь видеофайл 🎥",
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
            await message.answer("Нужно видео 🎬 Пришли видеофайл.")
            return
        file_id = document.file_id
        file_name = document.file_name or "video"
    else:
        file_id = video.file_id
        file_name = video.file_name or "video"

    await state.update_data(video_file_id=file_id, video_file_name=file_name)
    await state.set_state(SubtitlingStates.waiting_subtitles)
    await message.answer(
        "Теперь отправь файл субтитров .srt 📝", reply_markup=_menu_keyboard()
    )


@router.message(SubtitlingStates.waiting_subtitles)
async def subtitling_subtitles_handler(
    message: Message,
    state: FSMContext,
) -> None:
    document = message.document
    if document is None or document.file_name is None:
        await message.answer("Нужен файл .srt 📄 Отправь документ с расширением .srt.")
        return

    if not document.file_name.lower().endswith(".srt"):
        await message.answer("Нужен файл .srt 📄 Отправь корректный файл.")
        return

    await state.update_data(
        subtitle_file_id=document.file_id,
        subtitle_file_name=document.file_name,
    )
    await state.set_state(SubtitlingStates.confirm)
    data = await state.get_data()
    await message.answer(
        "Файлы получены ✅\n"
        f"Видео: {data.get('video_file_name')}\n"
        f"Субтитры: {data.get('subtitle_file_name')}\n\n"
        "Отправить задачу на выполнение?",
        reply_markup=_confirm_keyboard(),
    )


@router.message(SubtitlingStates.confirm, F.text == SEND_TASK_LABEL)
async def subtitling_confirm_send_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        await message.answer("Не найден идентификатор задачи. Начни заново.")
        await state.clear()
        await message.answer("Выбери тип задачи 👇", reply_markup=_task_type_keyboard())
        return

    usecase = await container.get(SubtitlingUsecase)
    await usecase.mark_ready(task_id)
    await state.clear()
    await message.answer(
        "Задача отправлена на выполнение 🚀",
        reply_markup=_task_type_keyboard(),
    )


@router.message(SubtitlingStates.confirm, F.text == CANCEL_TASK_LABEL)
async def subtitling_confirm_cancel_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        await message.answer("Не найден идентификатор задачи. Начни заново.")
        await state.clear()
        await message.answer("Выбери тип задачи 👇", reply_markup=_task_type_keyboard())
        return

    usecase = await container.get(SubtitlingUsecase)
    await usecase.mark_reject(task_id)
    await state.clear()
    await message.answer(
        "Задача отменена.",
        reply_markup=_task_type_keyboard(),
    )
