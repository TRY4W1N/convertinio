from collections.abc import Callable
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from common.domain.enums import TaskType

from tests.unit.presentation.stub import FakeContainer, FakeMessage, FakeState
from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase
from tgbot.infrastructure.manager_client import (
    ManagerClientUnauthorizedError,
    ManagerClientUserAlreadyExistsError,
)
from tgbot.presentation import messages
from tgbot.presentation.handlers.start import (
    menu_handler,
    start_handler,
    task_type_handler,
)
from tgbot.presentation.handlers.subtitling import (
    subtitling_confirm_cancel_handler,
    subtitling_confirm_send_handler,
    subtitling_subtitles_handler,
    subtitling_video_handler,
)
from tgbot.presentation.keyboards import (
    confirm_keyboard,
    menu_keyboard,
    task_type_keyboard,
)
from tgbot.presentation.states import SubtitlingStates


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
async def test_task_type_handler_non_subtitling_shows_notice(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.COMPRESSION, "COMPRESSION"),
    )
    usecase = SimpleNamespace(create_task=AsyncMock())
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await task_type_handler(message, state, container)

    # Assert
    message.answer.assert_awaited_once_with(
        messages.ONLY_SUBTITLING_TEXT,
        reply_markup=task_type_keyboard(),
    )


@pytest.mark.asyncio()
async def test_task_type_handler_subtitling_creates_task(
    state: FakeState,
    message_factory: Callable[..., FakeMessage],
    container_factory: Callable[[dict[type[object], object]], FakeContainer],
) -> None:
    # Arrange
    message = message_factory(
        text=messages.TASK_TYPE_LABELS.get(TaskType.SUBTITLING, "SUBTITLING"),
    )
    task_id = uuid4()
    usecase = SimpleNamespace(create_task=AsyncMock(return_value=task_id))
    container = container_factory({SubtitlingUsecase: usecase})

    # Act
    await task_type_handler(message, state, container)

    # Assert
    assert state.data.get("task_id") == task_id
    assert state.state == SubtitlingStates.waiting_video
    message.answer.assert_awaited_once_with(
        messages.VIDEO_REQUEST_TEXT,
        reply_markup=menu_keyboard(),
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
    await state.update_data(video_file_name="video.mp4")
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
    )
    usecase.mark_ready.assert_awaited_once_with(task_id, 123)
    assert state.cleared is True
    message.answer.assert_awaited_once_with(
        messages.TASK_SENT_TEXT,
        reply_markup=task_type_keyboard(),
    )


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
