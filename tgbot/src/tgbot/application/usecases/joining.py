from uuid import UUID

from common.domain.enums.file_type import FileType
from common.domain.enums.task_type import TaskType
from logs.func import get_logger

from tgbot.application import ports
from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskFileUploadTelegramItemSchema,
    TaskFileUploadTelegramRequestSchema,
)

logger = get_logger()


class JoinVideoUsecase:
    def __init__(self, manager_client: ports.ManagerClientProtocol) -> None:
        self._manager_client = manager_client

    async def create_task(self, user_id: int, video_list: list[str]) -> UUID:
        logger.debug("Join video create_task", user_id=user_id)
        payload = TaskCreateRequestSchema(
            type=TaskType.VIDEO_JOINING,
            params={"video_order_list": video_list},
        )
        response = await self._manager_client.task_create(
            payload,
            user_id=user_id,
        )
        return response.id

    async def mark_reject(self, task_id: UUID, user_id: int) -> None:
        logger.debug("Join mark_reject", task_id=str(task_id), user_id=user_id)
        await self._manager_client.task_mark_reject(
            task_id,
            user_id=user_id,
        )

    async def upload_telegram_files(
        self, task_id: UUID, user_id: int, video_files_id: list[str]
    ) -> None:
        logger.debug(
            "Join video upload_telegram_files",
            task_id=str(task_id),
            user_id=user_id,
            video_files_id=video_files_id,
        )

        payload = TaskFileUploadTelegramRequestSchema(
            files=[
                TaskFileUploadTelegramItemSchema(
                    file_type=FileType.VIDEO, file_id=file_id
                )
                for file_id in video_files_id
            ]
        )

        await self._manager_client.task_file_upload_telegram(
            task_id=task_id, payload=payload, user_id=user_id
        )

    async def mark_ready(
        self,
        task_id: UUID,
        user_id: int,
    ) -> None:
        logger.debug("Join video mark_ready", task_id=task_id, user_id=user_id)
        await self._manager_client.task_mark_ready(task_id=task_id, user_id=user_id)
