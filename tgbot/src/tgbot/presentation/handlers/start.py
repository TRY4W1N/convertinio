from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from common.domain.const import (
    DEFAULT_COMPRESSION_LEVEL,
    DEFAULT_CONVERTATION_FORMAT,
    DEFAULT_SUBTITLE_FONT_SIZE,
)
from common.domain.enums import TaskType
from dishka import AsyncContainer
from logs import get_logger

from tgbot.application.usecases import RegisterTelegramUsecase
from tgbot.infrastructure.manager_client import (
    ManagerClientUnauthorizedError,
    ManagerClientUnavailableError,
    ManagerClientUserAlreadyExistsError,
)
from tgbot.presentation import messages
from tgbot.presentation.helpers import user_id, username
from tgbot.presentation.keyboards import (
    params_decision_keyboard,
    task_type_keyboard,
)
from tgbot.presentation.states import (
    CompressionStates,
    ConvertationStates,
    JoinStates,
    SubtitlingStates,
)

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
    except ManagerClientUnavailableError:
        await message.answer(messages.SERVICE_UNAVAILABLE_TEXT)
        return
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
) -> None:
    task_type = messages.task_type_from_label(message.text or "")
    if task_type == TaskType.SUBTITLING:
        await state.update_data(font_size=DEFAULT_SUBTITLE_FONT_SIZE)
        await state.set_state(SubtitlingStates.waiting_params_decision)
        params_text = messages.format_params([("font_size", DEFAULT_SUBTITLE_FONT_SIZE)])
        await message.answer(
            messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
            reply_markup=params_decision_keyboard(),
        )
        return
    if task_type == TaskType.COMPRESSION:
        level = DEFAULT_COMPRESSION_LEVEL.name
        await state.update_data(level=level)
        await state.set_state(CompressionStates.waiting_params_decision)
        params_text = messages.format_params([("level", level)])
        await message.answer(
            messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
            reply_markup=params_decision_keyboard(),
        )
        return
    if task_type == TaskType.CONVERTATION:
        to_format = DEFAULT_CONVERTATION_FORMAT.value
        await state.update_data(to_format=to_format)
        await state.set_state(ConvertationStates.waiting_params_decision)
        params_text = messages.format_params([("to_format", to_format)])
        await message.answer(
            messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
            reply_markup=params_decision_keyboard(),
        )
        return
    if task_type == TaskType.VIDEO_JOINING:
        await state.set_state(JoinStates.waiting_main_videos)
        await message.answer(messages.JOIN_SEND_MAIN_VIDEOS_TEXT)
        return
    if task_type == TaskType.VIDEO_CUTTING:
        await state.clear()
        await message.answer(
            messages.TASK_NOT_IMPLEMENTED_TEXT,
            reply_markup=task_type_keyboard(),
        )
        return
    await message.answer(
        messages.UNSUPPORTED_TASK_TEXT,
        reply_markup=task_type_keyboard(),
    )
