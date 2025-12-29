from uuid import UUID

from common.domain.enums import TaskType

from tgbot.application import ports
from tgbot.application.schemas.manager.schemas import TaskCreateRequestSchema


class SubtitlingUsecase:
    def __init__(self, manager_client: ports.ManagerClientProtocol) -> None:
        self._manager_client = manager_client

    async def create_task(self, user_id: int) -> UUID:
        payload = TaskCreateRequestSchema(type=TaskType.SUBTITLING, params={})
        response = await self._manager_client.task_create(
            payload,
            user_id=user_id,
        )
        return response.id

    async def mark_ready(self, task_id: UUID, user_id: int) -> None:
        await self._manager_client.task_mark_ready(
            task_id,
            user_id=user_id,
        )

    async def mark_reject(self, task_id: UUID, user_id: int) -> None:
        await self._manager_client.task_mark_reject(
            task_id,
            user_id=user_id,
        )
