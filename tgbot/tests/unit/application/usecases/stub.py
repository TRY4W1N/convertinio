from datetime import UTC, datetime
from uuid import UUID, uuid4

from common.domain.enums import TaskStatus, TaskType

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
)


class FakeManagerClient:
    def __init__(self, task_id: UUID) -> None:
        self._task_id = task_id
        self.created_payloads: list[TaskCreateRequestSchema] = []
        self.ready_ids: list[UUID] = []
        self.reject_ids: list[UUID] = []

    async def task_create(
        self,
        payload: TaskCreateRequestSchema,
    ) -> TaskCreateResponseSchema:
        self.created_payloads.append(payload)
        return TaskCreateResponseSchema(
            id=self._task_id,
            user_id=uuid4(),
            created_at=datetime.now(tz=UTC),
        )

    async def task_get(self, task_id: UUID) -> TaskGetResponseSchema:
        return TaskGetResponseSchema(
            id=task_id,
            user_id=uuid4(),
            type=TaskType.SUBTITLING,
            params={},
            status=TaskStatus.READY_TO_QUEUE,
            error=None,
            msg=None,
            created_at=datetime.now(tz=UTC),
            updated_at=datetime.now(tz=UTC),
        )

    async def task_mark_ready(self, task_id: UUID) -> TaskMarkReadyResponseSchema:
        self.ready_ids.append(task_id)
        return TaskMarkReadyResponseSchema(
            id=task_id,
            user_id=uuid4(),
            status=TaskStatus.READY_TO_QUEUE,
        )

    async def task_mark_reject(self, task_id: UUID) -> TaskMarkRejectResponseSchema:
        self.reject_ids.append(task_id)
        return TaskMarkRejectResponseSchema(
            id=task_id,
            user_id=uuid4(),
            status=TaskStatus.REJECT,
        )
