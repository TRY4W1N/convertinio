from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from common.domain.const import DEFAULT_CONVERTATION_FORMAT
from common.domain.enums import VideoFormat
from dishka import AsyncContainer
from logs import get_logger

from tgbot.application.usecases import ConvertationUsecase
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
    video_format_keyboard,
)
from tgbot.presentation.states import ConvertationStates

router = Router()
logger = get_logger()


@router.message(ConvertationStates.waiting_params_decision)
async def convertation_params_decision_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    if message.text == messages.PARAMS_CHANGE_TEXT:
        await state.set_state(ConvertationStates.waiting_format)
        await message.answer(
            messages.CONVERTATION_FORMAT_REQUEST_TEXT,
            reply_markup=video_format_keyboard(),
        )
        return
    if message.text != messages.PARAMS_KEEP_DEFAULT_TEXT:
        to_format = await _get_format_from_state(state)
        params_text = messages.format_params([("to_format", to_format)])
        await message.answer(
            messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
            reply_markup=params_decision_keyboard(),
        )
        return

    to_format = await _get_format_from_state(state)
    await _create_task_and_request_video(
        message=message,
        state=state,
        to_format=to_format,
        container=container,
    )


@router.message(ConvertationStates.waiting_format)
async def convertation_format_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    fmt = _parse_format(message.text)
    if fmt is None:
        await message.answer(messages.CONVERTATION_FORMAT_INVALID_TEXT)
        return
    await state.update_data(to_format=fmt.value)
    await _create_task_and_request_video(
        message=message,
        state=state,
        to_format=fmt.value,
        container=container,
    )


@router.message(ConvertationStates.waiting_video)
async def convertation_video_handler(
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
    await state.set_state(ConvertationStates.confirm)
    data = await state.get_data()
    params_text = messages.format_params(
        [("to_format", data.get("to_format", DEFAULT_CONVERTATION_FORMAT.value))]
    )
    await message.answer(
        f"{messages.CONFIRM_TEXT}\n\n"
        f"Видео: {mono(data.get('video_file_name'))}\n\n"
        f"Параметры:\n{params_text}\n\n"
        f"{messages.SEND_CONFIRM_TEXT}",
        reply_markup=confirm_keyboard(),
    )


@router.message(ConvertationStates.confirm, F.text == messages.SEND_TASK_LABEL)
async def convertation_confirm_send_handler(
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
    video_file_name = data.get("video_file_name")
    if not isinstance(video_file_id, str):
        await message.answer(messages.TASK_STATUS_ERROR_TEXT)
        user_id_value = user_id(message)
        usecase = await container.get(ConvertationUsecase)
        await _try_reject_task(usecase, task_id, user_id_value)
        await state.clear()
        await message.answer(messages.GREETING_TEXT, reply_markup=task_type_keyboard())
        return

    user_id_value = user_id(message)
    usecase = await container.get(ConvertationUsecase)
    try:
        await usecase.upload_telegram_files(
            task_id,
            user_id_value,
            video_file_id,
            video_filename=video_file_name if isinstance(video_file_name, str) else None,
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


@router.message(ConvertationStates.confirm, F.text == messages.CANCEL_TASK_LABEL)
async def convertation_confirm_cancel_handler(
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
    usecase = await container.get(ConvertationUsecase)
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


def _parse_format(value: str | None) -> VideoFormat | None:
    if value is None:
        return None
    candidate = value.lower()
    try:
        return VideoFormat(candidate)
    except ValueError:
        return None


async def _get_format_from_state(state: FSMContext) -> str:
    data = await state.get_data()
    fmt = data.get("to_format")
    if isinstance(fmt, str):
        try:
            return VideoFormat(fmt.lower()).value
        except ValueError:
            pass
    return DEFAULT_CONVERTATION_FORMAT.value


async def _create_task_and_request_video(
    *,
    message: Message,
    state: FSMContext,
    to_format: str,
    container: AsyncContainer,
) -> None:
    user_id_value = user_id(message)
    usecase = await container.get(ConvertationUsecase)
    try:
        task_id = await usecase.create_task(user_id_value, to_format=to_format)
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
    await state.set_state(ConvertationStates.waiting_video)
    await message.answer(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


async def _try_reject_task(
    usecase: ConvertationUsecase,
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
