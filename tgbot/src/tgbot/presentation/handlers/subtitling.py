from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from dishka import AsyncContainer
from structlog import get_logger

from tgbot.application.usecases.subtitling import SubtitlingUsecase
from tgbot.infrastructure.manager_client import ManagerClientUnauthorizedError
from tgbot.presentation import messages
from tgbot.presentation.formatting import mono
from tgbot.presentation.helpers import user_id
from tgbot.presentation.keyboards import (
    confirm_keyboard,
    menu_keyboard,
    task_type_keyboard,
)
from tgbot.presentation.states import SubtitlingStates

router = Router()
logger = get_logger()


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
        reply_markup=menu_keyboard(),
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

    if not document.file_name.lower().endswith((".srt", ".txt")):
        await message.answer(messages.SUBTITLES_INVALID_TEXT)
        return

    await state.update_data(
        subtitle_file_id=document.file_id,
        subtitle_file_name=document.file_name,
    )
    await state.set_state(SubtitlingStates.confirm)
    data = await state.get_data()
    await message.answer(
        f"{messages.CONFIRM_TEXT}\n\n"
        f"Видео: {mono(data.get('video_file_name'))}\n"
        f"Субтитры: {mono(data.get('subtitle_file_name'))}\n\n"
        f"{messages.SEND_CONFIRM_TEXT}",
        reply_markup=confirm_keyboard(),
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
        await message.answer(messages.GREETING_TEXT, reply_markup=task_type_keyboard())
        return
    video_file_id = data.get("video_file_id")
    subtitle_file_id = data.get("subtitle_file_id")
    if not isinstance(video_file_id, str) or not isinstance(subtitle_file_id, str):
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        await state.clear()
        await message.answer(messages.GREETING_TEXT, reply_markup=task_type_keyboard())
        return

    user_id_value = user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        await usecase.upload_telegram_files(
            task_id,
            user_id_value,
            video_file_id,
            subtitle_file_id,
        )
        await usecase.mark_ready(task_id, user_id_value)
    except ManagerClientUnauthorizedError:
        raise
    except Exception:
        logger.exception("Failed to send files or mark task ready", task_id=task_id)
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        return
    await state.clear()
    await message.answer(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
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
        await message.answer(messages.GREETING_TEXT, reply_markup=task_type_keyboard())
        return

    user_id_value = user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        await usecase.mark_reject(task_id, user_id_value)
    except ManagerClientUnauthorizedError:
        raise
    except Exception:
        logger.exception("Failed to mark task reject", task_id=task_id)
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        return
    await state.clear()
    await message.answer(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )
