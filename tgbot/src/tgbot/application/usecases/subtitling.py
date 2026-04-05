from uuid import UUID

from common.domain.enums import FileType, TaskType
from logs import get_logger

from tgbot.application import ports
from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskFileUploadTelegramItemSchema,
    TaskFileUploadTelegramRequestSchema,
)

logger = get_logger()


class SubtitlingUsecase:
    def __init__(self, manager_client: ports.ManagerClientProtocol) -> None:
        self._manager_client = manager_client

    async def create_task(self, user_id: int, *, font_size: int) -> UUID:
        logger.debug("Subtitling create_task", user_id=user_id, font_size=font_size)
        payload = TaskCreateRequestSchema(
            type=TaskType.SUBTITLING,
            params={"font_size": font_size},
        )
        response = await self._manager_client.task_create(
            payload,
            user_id=user_id,
        )
        return response.id

    async def mark_ready(self, task_id: UUID, user_id: int) -> None:
        logger.debug("Subtitling mark_ready", task_id=str(task_id), user_id=user_id)
        await self._manager_client.task_mark_ready(
            task_id,
            user_id=user_id,
        )

    async def mark_reject(self, task_id: UUID, user_id: int) -> None:
        logger.debug("Subtitling mark_reject", task_id=str(task_id), user_id=user_id)
        await self._manager_client.task_mark_reject(
            task_id,
            user_id=user_id,
        )

    async def upload_telegram_files(
        self,
        task_id: UUID,
        user_id: int,
        video_file_id: str,
        subtitle_file_id: str,
        video_filename: str | None = None,
        subtitle_filename: str | None = None,
    ) -> None:
        logger.debug(
            "Subtitling upload_telegram_files",
            task_id=str(task_id),
            user_id=user_id,
            video_file_id=video_file_id,
            subtitle_file_id=subtitle_file_id,
        )
        payload = TaskFileUploadTelegramRequestSchema(
            files=[
                TaskFileUploadTelegramItemSchema(
                    file_type=FileType.VIDEO,
                    file_id=video_file_id,
                    filename=video_filename,
                ),
                TaskFileUploadTelegramItemSchema(
                    file_type=FileType.SUBTITLE,
                    file_id=subtitle_file_id,
                    filename=subtitle_filename,
                ),
            ]
        )
        await self._manager_client.task_file_upload_telegram(
            task_id,
            payload,
            user_id=user_id,
        )
