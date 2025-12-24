from typing import Protocol
from uuid import UUID

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
)


class ManagerClientProtocol(Protocol):
    async def task_create(
        self,
        payload: TaskCreateRequestSchema,
    ) -> TaskCreateResponseSchema: ...

    async def task_get(self, task_id: UUID) -> TaskGetResponseSchema: ...

    async def task_mark_ready(self, task_id: UUID) -> TaskMarkReadyResponseSchema: ...

    async def task_mark_reject(self, task_id: UUID) -> TaskMarkRejectResponseSchema: ...
