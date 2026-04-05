from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from dishka import AsyncContainer
from logs.func import get_logger

from tgbot.application.usecases.join import JoinVideoUsecase
from tgbot.infrastructure.manager_client.errors import (
    ManagerClientTelegramFileTooLargeError,
    ManagerClientUnauthorizedError,
    ManagerClientUnavailableError,
)
from tgbot.presentation import messages
from tgbot.presentation.helpers import user_id
from tgbot.presentation.keyboards import (
    confirm_keyboard,
    join_video_operator_keyboard,
    task_type_keyboard,
)
from tgbot.presentation.states import JoinStates

router = Router()
logger = get_logger()


@router.message(JoinStates.waiting_main_videos)
async def join_main_videos_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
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

    data = await state.get_data()
    video_id_list: list[str] = data.get("video_id_list", [])
    video_name_list: list[str | None] = data.get("video_name_list", [])
    video_id_list.append(file_id)
    video_name_list.append(file_name)
    await state.update_data(
        main_video_id=file_id,
        main_file_name=file_name,
        video_id_list=video_id_list,
        video_name_list=video_name_list,
    )

    await state.set_state(JoinStates.waiting_join_video)
    await message.answer(messages.JOIN_SEND_VIDEO_LIST_TEXT)


@router.message(JoinStates.waiting_join_video_operator)
async def join_video_operator_handler(
    message: Message,
    state: FSMContext,
) -> None:
    if message.text == messages.JOIN_MORE_VIDEO_TEXT:
        await state.set_state(JoinStates.waiting_join_video)
        await message.answer(messages.JOIN_SEND_VIDEO_TEXT)
        return
    if message.text == messages.SEND_TASK_LABEL:
        data = await state.get_data()
        main_file_name = data.get("main_file_name")

        video_id_list = data.get("video_id_list", [])

        await state.set_state(JoinStates.confirm)
        await message.answer(
            f"{messages.CONFIRM_TEXT}\n\n"
            f"Видео {main_file_name}\n\n"
            f"Количество присоединяемых видео: {len(video_id_list) - 1}\n\n"
            f"{messages.SEND_CONFIRM_TEXT}",
            reply_markup=confirm_keyboard(),
        )
        return

    await message.answer(
        messages.JOIN_OPERATOR_INVALID_TEXT,
        reply_markup=join_video_operator_keyboard(),
    )


@router.message(JoinStates.waiting_join_video)
async def join_video_handler(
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

    data = await state.get_data()
    video_id_list: list[str] = data.get("video_id_list", [])
    video_name_list: list[str | None] = data.get("video_name_list", [])
    video_id_list.append(file_id)
    video_name_list.append(file_name)

    await state.update_data(video_id_list=video_id_list, video_name_list=video_name_list)

    await state.set_state(JoinStates.waiting_join_video_operator)
    await message.answer(
        messages.JOIN_MORE_VIDEO_TEXT,
        reply_markup=join_video_operator_keyboard(),
    )


@router.message(JoinStates.confirm, F.text == messages.SEND_TASK_LABEL)
async def join_confirm_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    user_id_value = user_id(message)
    data = await state.get_data()
    main_video_id = data.get("main_video_id")
    video_id_list = data.get("video_id_list", [])
    video_name_list = data.get("video_name_list", [])
    if (
        not isinstance(main_video_id, str)
        or not isinstance(video_id_list, list)
        or len(video_id_list) < 2
        or any(not isinstance(file_id, str) for file_id in video_id_list)
    ):
        await state.clear()
        await message.answer(
            messages.TASK_STATUS_ERROR_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return

    await _create_task_and_request_video(
        message=message,
        state=state,
        container=container,
    )

    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        return

    usecase = await container.get(JoinVideoUsecase)
    try:
        await usecase.upload_telegram_files(
            task_id=task_id,
            user_id=user_id_value,
            video_files_id=video_id_list,
            video_filenames=video_name_list
            if isinstance(video_name_list, list)
            else None,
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
        await usecase.mark_ready(task_id=task_id, user_id=user_id_value)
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


@router.message(JoinStates.confirm, F.text == messages.CANCEL_TASK_LABEL)
async def join_confirm_cancel_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    data = await state.get_data()
    task_id = data.get("task_id")
    if not isinstance(task_id, UUID):
        await state.clear()
        await message.answer(
            messages.TASK_CANCELED_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return

    user_id_value = user_id(message)
    usecase = await container.get(JoinVideoUsecase)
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


async def _create_task_and_request_video(
    *,
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    user_id_value = user_id(message)
    usecase = await container.get(JoinVideoUsecase)
    try:
        task_id = await usecase.create_task(user_id=user_id_value)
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


async def _try_reject_task(
    usecase: JoinVideoUsecase,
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
