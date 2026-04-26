import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

from common.domain import enums

from manager.domain import types
from manager.infrastructure.repository.task_repository import TaskRepositoryPostgres


async def test_list_tasks_by_user_returns_list_items() -> None:
    # Arrange
    now = datetime.now(UTC)
    user_id = types.UserID(uuid.uuid4())
    task_id = uuid.uuid4()
    tx = Mock()
    tx.fetch_rows = AsyncMock(
        return_value=[
            {
                "id": task_id,
                "type": enums.TaskType.SUBTITLING.value,
                "status": enums.TaskStatus.PROCESSING.value,
                "error": None,
                "msg": "working",
                "created_at": now,
                "updated_at": now,
            }
        ]
    )
    repo = TaskRepositoryPostgres()

    # Act
    result = await repo.list_tasks_by_user(tx=tx, user_id=user_id, limit=10)

    # Assert
    assert len(result) == 1
    assert result[0].id == types.TaskID(task_id)
    assert result[0].type == enums.TaskType.SUBTITLING
    assert result[0].status == enums.TaskStatus.PROCESSING
    assert result[0].msg == "working"
    tx.fetch_rows.assert_awaited_once_with(
        """
        SELECT
            id, type, status, error, msg, created_at, updated_at
        FROM tasks
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2
        """,
        [user_id, 10],
    )


async def test_list_task_files_by_task_returns_files_in_created_order() -> None:
    now = datetime.now(UTC)
    task_id = types.TaskID(uuid.uuid4())
    first_file_id = uuid.uuid4()
    second_file_id = uuid.uuid4()
    tx = Mock()
    tx.fetch_rows = AsyncMock(
        return_value=[
            {
                "id": first_file_id,
                "task_id": task_id,
                "typeof": enums.FileType.VIDEO.value,
                "path": f"upload/{task_id}/first.mp4",
                "filename": "first.mp4",
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": second_file_id,
                "task_id": task_id,
                "typeof": enums.FileType.SUBTITLE.value,
                "path": f"upload/{task_id}/subtitle.srt",
                "filename": "subtitle.srt",
                "created_at": now,
                "updated_at": now,
            },
        ]
    )
    repo = TaskRepositoryPostgres()

    result = await repo.list_task_files_by_task(tx=tx, task_id=task_id)

    assert [item.id for item in result] == [first_file_id, second_file_id]
    assert result[0].typeof == enums.FileType.VIDEO
    assert result[0].filename == "first.mp4"
    assert result[1].typeof == enums.FileType.SUBTITLE
    assert result[1].filename == "subtitle.srt"
    tx.fetch_rows.assert_awaited_once_with(
        """
        SELECT
            id, task_id, typeof, path, filename, created_at, updated_at
        FROM task_files
        WHERE task_id = $1
        ORDER BY created_at ASC
        """,
        [task_id],
    )
