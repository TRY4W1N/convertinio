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
