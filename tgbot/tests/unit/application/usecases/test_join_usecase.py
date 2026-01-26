import pytest
from uuid import UUID
from common.domain.enums import TaskType, FileType

from tests.unit.application.usecases.stub import FakeManagerClient
from tgbot.application.usecases.join import JoinVideoUsecase



@pytest.mark.asyncio()
async def test_create_task_ok(
    join_usecase: JoinVideoUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    video_list = ["vid1", "vid2", "vid3"]
    res = await join_usecase.create_task(user_id, video_list=video_list)

    # Assert
    assert res == task_id
    assert len(manager_client.created_payloads) == 1
    assert manager_client.created_telegram_ids == [user_id]
    payload = manager_client.created_payloads[0]
    assert payload.type == TaskType.VIDEO_JOINING
    assert payload.params == {"video_order_list": video_list}


@pytest.mark.asyncio()
async def test_mark_ready_calls_manager_client(
    join_usecase: JoinVideoUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await join_usecase.mark_ready(task_id, user_id)

    # Assert
    assert manager_client.ready_ids == [task_id]
    assert manager_client.ready_telegram_ids == [user_id]
    

@pytest.mark.asyncio()
async def test_mark_reject_calls_manager_client(
    join_usecase: JoinVideoUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    # Act
    await join_usecase.mark_reject(task_id, user_id)

    # Assert
    assert manager_client.reject_ids == [task_id]
    assert manager_client.reject_telegram_ids == [user_id]


@pytest.mark.asyncio()
async def test_upload_telegram_files_calls_manager_client(
    join_usecase: JoinVideoUsecase,
    manager_client: FakeManagerClient,
    task_id: UUID,
    user_id: int,
) -> None:
    # Arrange
    video_files_id = ["file_1", "file_2"]

    # Act
    await join_usecase.upload_telegram_files(
        task_id, user_id, video_files_id=video_files_id
    )

    # Assert
    assert manager_client.telegram_upload_ids == [task_id]
    assert manager_client.telegram_upload_user_ids == [user_id]
    assert len(manager_client.telegram_upload_payloads) == 1
    payload = manager_client.telegram_upload_payloads[0]
    assert len(payload.files) == len(video_files_id)
    for i, file_item in enumerate(payload.files):
        assert file_item.file_type == FileType.VIDEO
        assert file_item.file_id == video_files_id[i]