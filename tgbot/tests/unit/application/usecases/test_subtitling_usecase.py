from uuid import UUID

import pytest
from common.domain.enums import FileType, TaskType

from tests.unit.application.usecases.stub import FakeManagerClient
from tgbot.application.schemas.manager.schemas import TaskFileUploadTelegramRequestSchema
from tgbot.application.usecases import SubtitlingUsecase


@pytest.mark.asyncio()
async def test_create_task_uses_subtitling_and_params(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    result = await subtitling_usecase.create_task(user_id, font_size=24)

    # Assert
    assert result == task_id
    assert len(manager_client.created_payloads) == 1
    assert manager_client.created_telegram_ids == [user_id]
    payload = manager_client.created_payloads[0]
    assert payload.type == TaskType.SUBTITLING
    assert payload.params == {"font_size": 24}


@pytest.mark.asyncio()
async def test_mark_ready_calls_manager_client(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await subtitling_usecase.mark_ready(task_id, user_id)

    # Assert
    assert manager_client.ready_ids == [task_id]
    assert manager_client.ready_telegram_ids == [user_id]


@pytest.mark.asyncio()
async def test_mark_reject_calls_manager_client(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await subtitling_usecase.mark_reject(task_id, user_id)

    # Assert
    assert manager_client.reject_ids == [task_id]
    assert manager_client.reject_telegram_ids == [user_id]


@pytest.mark.asyncio()
async def test_upload_telegram_files_sends_payload(
    subtitling_usecase: SubtitlingUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    video_file_id = "video-1"
    subtitle_file_id = "subs-1"

    # Act
    await subtitling_usecase.upload_telegram_files(
        task_id,
        user_id,
        video_file_id,
        subtitle_file_id,
        video_filename="video.mp4",
        subtitle_filename="captions.srt",
    )

    # Assert
    assert manager_client.telegram_upload_ids == [task_id]
    assert manager_client.telegram_upload_user_ids == [user_id]
    assert len(manager_client.telegram_upload_payloads) == 1
    payload = manager_client.telegram_upload_payloads[0]
    assert isinstance(payload, TaskFileUploadTelegramRequestSchema)
    assert [item.file_type for item in payload.files] == [
        FileType.VIDEO,
        FileType.SUBTITLE,
    ]
    assert [item.file_id for item in payload.files] == [
        video_file_id,
        subtitle_file_id,
    ]
    assert [item.filename for item in payload.files] == [
        "video.mp4",
        "captions.srt",
    ]
