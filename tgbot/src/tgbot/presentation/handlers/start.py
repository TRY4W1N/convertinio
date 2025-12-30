from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from common.domain.enums import TaskType
from dishka import AsyncContainer
from structlog import get_logger

from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase
from tgbot.infrastructure.manager_client import (
    ManagerClientUnauthorizedError,
    ManagerClientUserAlreadyExistsError,
)
from tgbot.presentation import messages
from tgbot.presentation.helpers import user_id, username
from tgbot.presentation.keyboards import menu_keyboard, task_type_keyboard
from tgbot.presentation.states import SubtitlingStates

router = Router()
logger = get_logger()


@router.message(CommandStart())
async def start_handler(
    message: Message,
    state: FSMContext,
    container: AsyncContainer,
) -> None:
    await state.clear()
    user_id_value = user_id(message)
    username_value = username(message)
    usecase = await container.get(RegisterTelegramUsecase)
    try:
        await usecase.register(user_id_value, username_value)
    except ManagerClientUserAlreadyExistsError:
        await message.answer(
            messages.ALREADY_REGISTERED_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    except ManagerClientUnauthorizedError:
        raise
    except Exception:
        logger.exception("Failed to register telegram user", user_id=user_id_value)
    await message.answer(
        messages.GREETING_TEXT,
        reply_markup=task_type_keyboard(),
    )


@router.message(Command("menu"))
@router.message(F.text == messages.MENU_TEXT)
async def menu_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        messages.GREETING_TEXT,
        reply_markup=task_type_keyboard(),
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
            reply_markup=task_type_keyboard(),
        )
        return

    user_id_value = user_id(message)
    usecase = await container.get(SubtitlingUsecase)
    try:
        task_id = await usecase.create_task(user_id_value)
    except ManagerClientUnauthorizedError:
        raise
    except Exception:
        logger.exception("Failed to create task")
        await message.answer(messages.TASK_CREATE_ERROR_TEXT)
        return
    await state.update_data(task_id=task_id)
    await state.set_state(SubtitlingStates.waiting_video)
    await message.answer(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )
