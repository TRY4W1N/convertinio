from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from common.domain.const import (
    DEFAULT_COMPRESSION_LEVEL,
    DEFAULT_CONVERTATION_FORMAT,
    DEFAULT_SUBTITLE_FONT_SIZE,
)
from common.domain.enums import TaskType

from tests.unit.presentation.stub import FakeContainer, FakeMessage, FakeState
from tgbot.application.usecases import (
    CompressionUsecase,
    ConvertationUsecase,
    JoinVideoUsecase,
    RegisterTelegramUsecase,
    SubtitlingUsecase,
)
from tgbot.infrastructure.manager_client import (
    ManagerClientUnauthorizedError,
    ManagerClientUnavailableError,
    ManagerClientUserAlreadyExistsError,
)
from tgbot.presentation import messages
from tgbot.presentation.handlers.compression import (
    compression_confirm_cancel_handler,
    compression_confirm_send_handler,
    compression_level_handler,
    compression_params_decision_handler,
    compression_video_handler,
)
from tgbot.presentation.handlers.convertation import (
    convertation_confirm_cancel_handler,
    convertation_confirm_send_handler,
    convertation_format_handler,
    convertation_params_decision_handler,
    convertation_video_handler,
)
from tgbot.presentation.handlers.fallback import fallback_message_handler
from tgbot.presentation.handlers.join import (
    join_confirm_cancel_handler,
    join_confirm_handler,
    join_video_operator_handler,
)
from tgbot.presentation.handlers.start import (
    menu_handler,
    start_handler,
    task_type_handler,
)
from tgbot.presentation.handlers.subtitling import (
    subtitling_confirm_cancel_handler,
    subtitling_confirm_send_handler,
    subtitling_font_size_handler,
    subtitling_params_decision_handler,
    subtitling_subtitles_handler,
    subtitling_video_handler,
)
from tgbot.presentation.keyboards import (
    compress_level_keyboard,
    confirm_keyboard,
    join_video_operator_keyboard,
    menu_keyboard,
    params_decision_keyboard,
    task_type_keyboard,
    video_format_keyboard,
)
from tgbot.presentation.states import (
    CompressionStates,
    ConvertationStates,
    JoinStates,
    SubtitlingStates,
)


@pytest.mark.asyncio()
async def test_start_handler_registers_user_and_shows_greeting(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(register=AsyncMock())
    container = container_factory({RegisterTelegramUsecase: usecase})

    # Act
    await start_handler(message, state, container)

    # Assert
    usecase.register.assert_awaited_once_with(123, "tester")
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.GREETING_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_start_handler_user_already_exists_shows_menu(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        register=AsyncMock(
            side_effect=ManagerClientUserAlreadyExistsError(
                status=409,
                message="exists",
                payload=None,
                error_code="user_already_exists",
            )
        )
    )
    container = container_factory({RegisterTelegramUsecase: usecase})

    # Act
    await start_handler(message, state, container)

    # Assert
    message.answer.assert_awaited_once_with(
        messages.ALREADY_REGISTERED_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_start_handler_unauthorized_raises(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        register=AsyncMock(
            side_effect=ManagerClientUnauthorizedError(
                status=401,
                message="unauthorized",
                payload=None,
                error_code="unauthorized",
            )
        )
    )
    container = container_factory({RegisterTelegramUsecase: usecase})

    # Act / Assert
    with pytest.raises(ManagerClientUnauthorizedError):
        await start_handler(message, state, container)


@pytest.mark.asyncio()
async def test_start_handler_unavailable_shows_notice(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        register=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        )
    )
    container = container_factory({RegisterTelegramUsecase: usecase})

    # Act
    await start_handler(message, state, container)

    # Assert
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_menu_handler_shows_greeting(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory()

    # Act
    await menu_handler(message, state)

    # Assert
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.GREETING_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_fallback_handler_requests_start(
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(text="???")

    # Act
    await fallback_message_handler(message)

    # Assert
    message.answer.assert_awaited_once_with(messages.UNKNOWN_MESSAGE_TEXT)


@pytest.mark.asyncio()
async def test_task_type_handler_non_subtitling_shows_notice(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.VIDEO_JOINING, "VIDEO_JOINING"),
    )

    # Act
    await task_type_handler(message, state)

    # Assert
    assert state.state == JoinStates.waiting_main_videos
    message.answer.assert_awaited_once_with(messages.JOIN_SEND_MAIN_VIDEOS_TEXT)


@pytest.mark.asyncio()
async def test_task_type_handler_video_cutting_shows_not_implemented_notice(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.VIDEO_CUTTING, "VIDEO_CUTTING"),
    )

    # Act
    await task_type_handler(message, state)

    # Assert
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_NOT_IMPLEMENTED_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_task_type_handler_subtitling_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.SUBTITLING, "SUBTITLING"),
    )

    # Act
    await task_type_handler(message, state)

    # Assert
    assert state.data.get("font_size") == DEFAULT_SUBTITLE_FONT_SIZE
    assert state.state == SubtitlingStates.waiting_params_decision
    params_text = messages.format_params([("font_size", DEFAULT_SUBTITLE_FONT_SIZE)])
    message.answer.assert_awaited_once_with(
        messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
        reply_markup=params_decision_keyboard(),
    )


@pytest.mark.asyncio()
async def test_task_type_handler_compression_shows_defaults(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.COMPRESSION, "COMPRESSION"),
    )

    # Act
    await task_type_handler(message, state)

    # Assert
    assert state.data.get("level") == DEFAULT_COMPRESSION_LEVEL.name
    assert state.state == CompressionStates.waiting_params_decision
    params_text = messages.format_params([("level", DEFAULT_COMPRESSION_LEVEL.name)])
    message.answer.assert_awaited_once_with(
        messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
        reply_markup=params_decision_keyboard(),
    )


@pytest.mark.asyncio()
async def test_task_type_handler_convertation_shows_defaults(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.CONVERTATION, "CONVERTATION"),
    )

    # Act
    await task_type_handler(message, state)

    # Assert
    assert state.data.get("to_format") == DEFAULT_CONVERTATION_FORMAT.value
    assert state.state == ConvertationStates.waiting_params_decision
    params_text = messages.format_params(
        [("to_format", DEFAULT_CONVERTATION_FORMAT.value)]
    )
    message.answer.assert_awaited_once_with(
        messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
        reply_markup=params_decision_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_video_handler_requires_video(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory()

    # Act
    await subtitling_video_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(messages.VIDEO_REQUIRED_TEXT)


@pytest.mark.asyncio()
async def test_subtitling_params_decision_invalid_text_repeats_defaults(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(font_size=30)
    message = message_factory(text="???")
    container = container_factory({})

    # Act
    await subtitling_params_decision_handler(message, state, container)

    # Assert
    params_text = messages.format_params([("font_size", 30)])
    message.answer.assert_awaited_once_with(
        messages.PARAMS_DEFAULTS_TEXT.format(params=params_text),
        reply_markup=params_decision_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_font_size_handler_invalid(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="0")
    container = container_factory({})

    # Act
    await subtitling_font_size_handler(message, state, container)

    # Assert
    message.answer.assert_awaited_once_with(messages.FONT_SIZE_INVALID_TEXT)


@pytest.mark.asyncio()
async def test_subtitling_font_size_handler_valid_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="18")
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_font_size_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.data.get("font_size") == 18
    assert state.state == SubtitlingStates.waiting_video
    usecase.create_task.assert_awaited_once_with(123, font_size=18)
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_video_handler_accepts_video(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    video = SimpleNamespace(file_id="video-1", file_name="video.mp4")
    message = message_factory(video=video)

    # Act
    await subtitling_video_handler(message, state)

    # Assert
    assert state.data == {"video_file_id": "video-1", "video_file_name": "video.mp4"}
    assert state.state == SubtitlingStates.waiting_subtitles
    message.answer.assert_awaited_once_with(
        messages.SUBTITLES_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_subtitles_handler_requires_document(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory()

    # Act
    await subtitling_subtitles_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(messages.SUBTITLES_REQUIRED_TEXT)


@pytest.mark.asyncio()
async def test_subtitling_subtitles_handler_invalid_extension(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    document = SimpleNamespace(file_id="doc-1", file_name="notes.pdf")
    message = message_factory(document=document)

    # Act
    await subtitling_subtitles_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(messages.SUBTITLES_INVALID_TEXT)


@pytest.mark.asyncio()
async def test_subtitling_subtitles_handler_shows_confirm(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    await state.update_data(video_file_name="video.mp4", font_size=20)
    document = SimpleNamespace(file_id="doc-1", file_name="subs.srt")
    message = message_factory(document=document)

    # Act
    await subtitling_subtitles_handler(message, state)

    # Assert
    assert state.data.get("subtitle_file_id") == "doc-1"
    assert state.data.get("subtitle_file_name") == "subs.srt"
    assert state.state == SubtitlingStates.confirm
    call = message.answer.await_args
    assert call is not None
    text = call.args[0]
    assert messages.CONFIRM_TEXT in text
    assert "<code>video.mp4</code>" in text
    assert "<code>subs.srt</code>" in text
    assert "<code>Размер шрифта</code>" in text
    assert "<code>20</code>" in text
    assert call.kwargs["reply_markup"] == confirm_keyboard()


@pytest.mark.asyncio()
async def test_subtitling_confirm_send_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_subtitling_confirm_send_handler_missing_files(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_STATUS_ERROR_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)


@pytest.mark.asyncio()
async def test_subtitling_confirm_send_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        subtitle_file_id="sub-1",
        video_file_name="video.mp4",
        subtitle_file_name="captions.srt",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        "sub-1",
        video_filename="video.mp4",
        subtitle_filename="captions.srt",
    )
    usecase.mark_ready.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_confirm_send_handler_unavailable_on_upload(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        subtitle_file_id="sub-1",
        video_file_name="video.mp4",
        subtitle_file_name="captions.srt",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        ),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        "sub-1",
        video_filename="video.mp4",
        subtitle_filename="captions.srt",
    )
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_subtitling_confirm_send_handler_unauthorized_raises(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        subtitle_file_id="sub-1",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(
            side_effect=ManagerClientUnauthorizedError(
                status=401,
                message="unauthorized",
                payload=None,
                error_code="unauthorized",
            )
        ),
        mark_ready=AsyncMock(),
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act / Assert
    with pytest.raises(ManagerClientUnauthorizedError):
        await subtitling_confirm_send_handler(message, state, container)


@pytest.mark.asyncio()
async def test_subtitling_confirm_cancel_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_cancel_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_subtitling_confirm_cancel_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await subtitling_confirm_cancel_handler(message, state, container)

    # Assert
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_subtitling_confirm_cancel_handler_unauthorized_raises(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(
        mark_reject=AsyncMock(
            side_effect=ManagerClientUnauthorizedError(
                status=401,
                message="unauthorized",
                payload=None,
                error_code="unauthorized",
            )
        )
    )
    container = container_factory({SubtitlingUsecase: usecase})

    # Act / Assert
    with pytest.raises(ManagerClientUnauthorizedError):
        await subtitling_confirm_cancel_handler(message, state, container)


@pytest.mark.asyncio()
async def test_join_confirm_cancel_handler_without_task_id_cancels_locally(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
        video_name_list=["first.mp4", "second.mp4"],
    )
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_cancel_handler(message, state, container)

    # Assert
    usecase.mark_reject.assert_not_called()
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_join_video_operator_handler_invalid_text_repeats_operator_prompt(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory(text="bad input")

    # Act
    await join_video_operator_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(
        messages.JOIN_OPERATOR_INVALID_TEXT,
        reply_markup=join_video_operator_keyboard(),
    )


@pytest.mark.asyncio()
async def test_join_confirm_handler_create_task_unavailable_does_not_send_extra_messages(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
    )
    message = message_factory()
    usecase = SimpleNamespace(
        create_task=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        ),
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_not_called()
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_not_called()
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_join_confirm_handler_requires_at_least_two_videos(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1"],
    )
    message = message_factory()
    usecase = SimpleNamespace(
        create_task=AsyncMock(),
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.create_task.assert_not_called()
    usecase.upload_telegram_files.assert_not_called()
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_not_called()
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_STATUS_ERROR_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_join_confirm_handler_create_task_error_does_not_send_extra_messages(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
    )
    message = message_factory()
    usecase = SimpleNamespace(
        create_task=AsyncMock(side_effect=RuntimeError("boom")),
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_not_called()
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_not_called()
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_CREATE_ERROR_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_join_confirm_handler_success() -> None:
    # Arrange
    state = FakeState()
    task_id = uuid4()
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
    )
    message = FakeMessage(
        from_user=SimpleNamespace(id=123, username="tester", full_name="Test User")
    )
    usecase = SimpleNamespace(
        create_task=AsyncMock(return_value=task_id),
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
    )
    container = FakeContainer({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.create_task.assert_awaited_once_with(user_id=123)
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id=task_id,
        user_id=123,
        video_files_id=["video-1", "video-2"],
        video_filenames=[],
    )
    usecase.mark_ready.assert_awaited_once_with(task_id=task_id, user_id=123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_join_confirm_handler_mark_ready_error_rejects_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
        video_name_list=["first.mp4", "second.mp4"],
    )
    message = message_factory()
    usecase = SimpleNamespace(
        create_task=AsyncMock(return_value=task_id),
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        ),
        mark_reject=AsyncMock(),
    )
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id=task_id,
        user_id=123,
        video_files_id=["video-1", "video-2"],
        video_filenames=["first.mp4", "second.mp4"],
    )
    usecase.mark_ready.assert_awaited_once_with(task_id=task_id, user_id=123)
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_join_confirm_handler_upload_error_rejects_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        main_video_id="video-1",
        video_id_list=["video-1", "video-2"],
        video_name_list=["first.mp4", "second.mp4"],
    )
    message = message_factory()
    usecase = SimpleNamespace(
        create_task=AsyncMock(return_value=task_id),
        upload_telegram_files=AsyncMock(side_effect=RuntimeError("boom")),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({JoinVideoUsecase: usecase})

    # Act
    await join_confirm_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id=task_id,
        user_id=123,
        video_files_id=["video-1", "video-2"],
        video_filenames=["first.mp4", "second.mp4"],
    )
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_STATUS_ERROR_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_compression_params_decision_change_requests_level(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text=messages.PARAMS_CHANGE_TEXT)
    container = container_factory({})

    # Act
    await compression_params_decision_handler(message, state, container)

    # Assert
    assert state.state == CompressionStates.waiting_level
    message.answer.assert_awaited_once_with(
        messages.COMPRESSION_LEVEL_REQUEST_TEXT,
        reply_markup=compress_level_keyboard(),
    )


@pytest.mark.asyncio()
async def test_compression_params_decision_keep_default_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(level="ULTRA")
    message = message_factory(text=messages.PARAMS_KEEP_DEFAULT_TEXT)
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_params_decision_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.state == CompressionStates.waiting_video
    usecase.create_task.assert_awaited_once_with(123, level="ULTRA")
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_compression_level_handler_invalid(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="BAD")
    container = container_factory({})

    # Act
    await compression_level_handler(message, state, container)

    # Assert
    message.answer.assert_awaited_once_with(messages.COMPRESSION_LEVEL_INVALID_TEXT)


@pytest.mark.asyncio()
async def test_compression_level_handler_valid_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="STRONG")
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_level_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.data.get("level") == "STRONG"
    assert state.state == CompressionStates.waiting_video
    usecase.create_task.assert_awaited_once_with(123, level="STRONG")
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_compression_video_handler_shows_confirm(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    await state.update_data(level="STRONG")
    video = SimpleNamespace(file_id="video-1", file_name="video.mp4")
    message = message_factory(video=video)

    # Act
    await compression_video_handler(message, state)

    # Assert
    assert state.state == CompressionStates.confirm
    call = message.answer.await_args
    assert call is not None
    text = call.args[0]
    assert messages.CONFIRM_TEXT in text
    assert "<code>video.mp4</code>" in text
    assert "<code>Уровень сжатия</code>" in text
    assert "<code>STRONG</code>" in text
    assert call.kwargs["reply_markup"] == confirm_keyboard()


@pytest.mark.asyncio()
async def test_compression_video_handler_requires_video(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory()

    # Act
    await compression_video_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(messages.VIDEO_REQUIRED_TEXT)


@pytest.mark.asyncio()
async def test_compression_confirm_send_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_compression_confirm_send_handler_missing_files(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_STATUS_ERROR_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)


@pytest.mark.asyncio()
async def test_compression_confirm_send_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        video_file_name="video.mp4",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
    )
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        video_filename="video.mp4",
    )
    usecase.mark_ready.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_compression_confirm_send_handler_unavailable_on_mark_ready(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        video_file_name="video.mp4",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        ),
        mark_reject=AsyncMock(),
    )
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        video_filename="video.mp4",
    )
    usecase.mark_ready.assert_awaited_once_with(task_id, 123)
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_compression_confirm_cancel_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_cancel_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_compression_confirm_cancel_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({CompressionUsecase: usecase})

    # Act
    await compression_confirm_cancel_handler(message, state, container)

    # Assert
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_convertation_params_decision_change_requests_format(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text=messages.PARAMS_CHANGE_TEXT)
    container = container_factory({})

    # Act
    await convertation_params_decision_handler(message, state, container)

    # Assert
    assert state.state == ConvertationStates.waiting_format
    message.answer.assert_awaited_once_with(
        messages.CONVERTATION_FORMAT_REQUEST_TEXT,
        reply_markup=video_format_keyboard(),
    )


@pytest.mark.asyncio()
async def test_convertation_params_decision_keep_default_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    await state.update_data(to_format="mp4")
    message = message_factory(text=messages.PARAMS_KEEP_DEFAULT_TEXT)
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_params_decision_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.state == ConvertationStates.waiting_video
    usecase.create_task.assert_awaited_once_with(123, to_format="mp4")
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_convertation_format_handler_invalid(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="BAD")
    container = container_factory({})

    # Act
    await convertation_format_handler(message, state, container)

    # Assert
    message.answer.assert_awaited_once_with(messages.CONVERTATION_FORMAT_INVALID_TEXT)


@pytest.mark.asyncio()
async def test_convertation_format_handler_valid_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(text="mkv")
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_format_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.data.get("to_format") == "mkv"
    assert state.state == ConvertationStates.waiting_video
    usecase.create_task.assert_awaited_once_with(123, to_format="mkv")
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
    )


@pytest.mark.asyncio()
async def test_convertation_video_handler_shows_confirm(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    await state.update_data(to_format="mp4")
    video = SimpleNamespace(file_id="video-1", file_name="video.mp4")
    message = message_factory(video=video)

    # Act
    await convertation_video_handler(message, state)

    # Assert
    assert state.state == ConvertationStates.confirm
    call = message.answer.await_args
    assert call is not None
    text = call.args[0]
    assert messages.CONFIRM_TEXT in text
    assert "<code>video.mp4</code>" in text
    assert "<code>Итоговый формат</code>" in text
    assert "<code>mp4</code>" in text
    assert call.kwargs["reply_markup"] == confirm_keyboard()


@pytest.mark.asyncio()
async def test_convertation_video_handler_requires_video(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
) -> None:
    # Arrange
    message = message_factory()

    # Act
    await convertation_video_handler(message, state)

    # Assert
    message.answer.assert_awaited_once_with(messages.VIDEO_REQUIRED_TEXT)


@pytest.mark.asyncio()
async def test_convertation_confirm_send_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
    )
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_convertation_confirm_send_handler_missing_files(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_send_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_STATUS_ERROR_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)


@pytest.mark.asyncio()
async def test_convertation_confirm_send_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        video_file_name="video.mov",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(),
        mark_ready=AsyncMock(),
    )
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        video_filename="video.mov",
    )
    usecase.mark_ready.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_convertation_confirm_send_handler_unavailable_on_upload(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(
        task_id=task_id,
        video_file_id="video-1",
        video_file_name="video.mov",
    )
    message = message_factory()
    usecase = SimpleNamespace(
        upload_telegram_files=AsyncMock(
            side_effect=ManagerClientUnavailableError(
                status=0,
                message="unavailable",
                payload=None,
                error_code=None,
            )
        ),
        mark_ready=AsyncMock(),
        mark_reject=AsyncMock(),
    )
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_send_handler(message, state, container)

    # Assert
    usecase.upload_telegram_files.assert_awaited_once_with(
        task_id,
        123,
        "video-1",
        video_filename="video.mov",
    )
    usecase.mark_ready.assert_not_called()
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(messages.SERVICE_UNAVAILABLE_TEXT)


@pytest.mark.asyncio()
async def test_convertation_confirm_cancel_handler_missing_task_id(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_cancel_handler(message, state, container)

    # Assert
    assert state.cleared is True
    assert message.answer.await_count == 2
    first_call = message.answer.await_args_list[0]
    second_call = message.answer.await_args_list[1]
    assert first_call.args[0] == messages.TASK_ID_MISSING_TEXT
    assert second_call.args[0] == messages.GREETING_TEXT
    assert second_call.kwargs["reply_markup"] == task_type_keyboard()


@pytest.mark.asyncio()
async def test_convertation_confirm_cancel_handler_success(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    task_id = uuid4()
    await state.update_data(task_id=task_id)
    message = message_factory()
    usecase = SimpleNamespace(mark_reject=AsyncMock())
    container = container_factory({ConvertationUsecase: usecase})

    # Act
    await convertation_confirm_cancel_handler(message, state, container)

    # Assert
    usecase.mark_reject.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_CANCELED_TEXT,
        reply_markup=task_type_keyboard(),
    )
