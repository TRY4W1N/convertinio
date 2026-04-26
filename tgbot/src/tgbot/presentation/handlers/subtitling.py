from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from common.domain.const import DEFAULT_SUBTITLE_FONT_SIZE
from dishka import AsyncContainer
from logs import get_logger

from tgbot.application.usecases import SubtitlingUsecase
from tgbot.infrastructure.manager_client import (
    ManagerClientTelegramFileTooLargeError,
    ManagerClientUnauthorizedError,
    ManagerClientUnavailableError,
)
from tgbot.presentation import messages
from tgbot.presentation.formatting import mono
from tgbot.presentation.helpers import user_id
from tgbot.presentation.keyboards import (
    confirm_keyboard,
    menu_keyboard,
    params_decision_keyboard,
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
    font_size = data.get("font_size")
    params_text = messages.format_params(
        [("font_size", font_size if isinstance(font_size, int) else "?")]
    )
    await message.answer(
        f"{messages.CONFIRM_TEXT}\n\n"
        f"Видео: {mono(data.get('video_file_name'))}\n"
        f"Субтитры: {mono(data.get('subtitle_file_name'))}\n\n"
        f"Параметры:\n{params_text}\n\n"
        f"{messages.SEND_CONFIRM_TEXT}",
        reply_markup=confirm_keyboard(),
    )


@router.message(SubtitlingStates.waiting_params_decision)
async def subtitling_params_decision_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    if message.text == messages.PARAMS_CHANGE_TEXT:
        await state.set_state(SubtitlingStates.waiting_font_size)
        await message.answer(
            messages.FONT_SIZE_REQUEST_TEXT,
            reply_markup=menu_keyboard(),
        )
        return
    if message.text != messages.PARAMS_KEEP_DEFAULT_TEXT:
        font_size = await _get_font_size_from_state(state)
        params_text = messages.format_params([("font_size", font_size)])
        await message.answer(
            messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
            reply_markup=params_decision_keyboard(),
        )
        return

    font_size = await _get_font_size_from_state(state)
    await _create_task_and_request_video(
        message=message,
        state=state,
        font_size=font_size,
        container=container,
    )


@router.message(SubtitlingStates.waiting_font_size)
async def subtitling_font_size_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    font_size = _parse_font_size(message.text)
    if font_size is None:
        await message.answer(messages.FONT_SIZE_INVALID_TEXT)
        return
    await state.update_data(font_size=font_size)
    await _create_task_and_request_video(
        message=message,
        state=state,
        font_size=font_size,
        container=container,
    )


async def _create_task_and_request_video(
    *,
    message: Message,
    state: FSMContext,
    font_size: int,
    container: AsyncContainer,
) -> None:
    user_id_value = user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        task_id = await usecase.create_task(user_id_value, font_size=font_size)
    except ManagerClientUnauthorizedError:
        raise
    except ManagerClientUnavailableError:
        await state.clear()
        await message.answer(messages.SERVICE_UNAVAILABLE_TEXT)
        return
    except Exception:
        logger.exception("Failed to create task")
        await state.clear()
        await message.answer(
            messages.TASK_CREATE_ERROR_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    await state.update_data(task_id=task_id)
    await state.set_state(SubtitlingStates.waiting_video)
    await message.answer(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


def _parse_font_size(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        parsed = int(value)
    except ValueError:
        return None
    if 1 <= parsed <= 100:
        return parsed
    return None


async def _get_font_size_from_state(state: FSMContext) -> int:
    data = await state.get_data()
    font_size = data.get("font_size")
    if isinstance(font_size, int) and 1 <= font_size <= 100:
        return font_size
    return DEFAULT_SUBTITLE_FONT_SIZE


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
    video_file_name = data.get("video_file_name")
    subtitle_file_name = data.get("subtitle_file_name")
    if not isinstance(video_file_id, str) or not isinstance(subtitle_file_id, str):
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        user_id_value = user_id(message)
        usecase = await container.get(SubtitlingUsecase)
        await _try_reject_task(usecase, task_id, user_id_value)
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
            video_filename=video_file_name if isinstance(video_file_name, str) else None,
            subtitle_filename=(
                subtitle_file_name if isinstance(subtitle_file_name, str) else None
            ),
        )
    except ManagerClientUnauthorizedError:
        raise
    except ManagerClientUnavailableError:
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(messages.SERVICE_UNAVAILABLE_TEXT)
        return
    except ManagerClientTelegramFileTooLargeError:
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(
            messages.TASK_FILE_TOO_LARGE_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    except Exception:
        logger.exception(
            "Failed to upload telegram files",
            task_id=str(task_id),
        )
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(
            messages.TASK_STATUS_ERROR_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return

    try:
        await usecase.mark_ready(task_id, user_id_value)
    except ManagerClientUnauthorizedError:
        raise
    except ManagerClientUnavailableError:
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(messages.SERVICE_UNAVAILABLE_TEXT)
        return
    except Exception:
        logger.exception(
            "Failed to mark task ready",
            task_id=str(task_id),
        )
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(
            messages.TASK_STATUS_ERROR_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    await state.clear()
    logger.info("Task sent")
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
    except ManagerClientUnavailableError:
        await state.clear()
        await message.answer(messages.SERVICE_UNAVAILABLE_TEXT)
        return
    except Exception:
        logger.exception("Failed to mark task reject", task_id=str(task_id))
        await state.clear()
        await message.answer(
            messages.TASK_STATUS_ERROR_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    await state.clear()
    logger.info("Task canceled")
    await message.answer(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )


async def _try_reject_task(
    usecase: SubtitlingUsecase,
    task_id: UUID,
    user_id_value: int,
) -> None:
    try:
        await usecase.mark_reject(task_id, user_id_value)
    except Exception:
        logger.exception(
            "Failed to mark task reject after error",
            task_id=str(task_id),
        )
