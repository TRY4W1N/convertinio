from datetime import UTC, datetime
from uuid import UUID, uuid4

from common.domain.enums import FileType, TaskStatus, TaskType

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileUploadResponseSchema,
    TaskFileUploadTelegramRequestSchema,
    TaskFileUploadTelegramResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
)


class FakeManagerClient:
    def __init__(self, task_id: UUID) -> None:
        self._task_id = task_id
        self.created_payloads: list[TaskCreateRequestSchema] = []
        self.created_telegram_ids: list[int] = []
        self.ready_ids: list[UUID] = []
        self.ready_telegram_ids: list[int] = []
        self.reject_ids: list[UUID] = []
        self.reject_telegram_ids: list[int] = []
        self.telegram_upload_ids: list[UUID] = []
        self.telegram_upload_payloads: list[TaskFileUploadTelegramRequestSchema] = []
        self.telegram_upload_user_ids: list[int] = []
        self.register_payloads: list[UserRegisterTelegramRequestSchema] = []

    async def task_create(
        self,
        payload: TaskCreateRequestSchema,
        *,
        user_id: int,
    ) -> TaskCreateResponseSchema:
        self.created_payloads.append(payload)
        self.created_telegram_ids.append(user_id)
        return TaskCreateResponseSchema(
            id=self._task_id,
            user_id=uuid4(),
            created_at=datetime.now(tz=UTC),
        )

    async def task_get(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskGetResponseSchema:
        _ = user_id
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

    async def task_mark_ready(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkReadyResponseSchema:
        self.ready_ids.append(task_id)
        self.ready_telegram_ids.append(user_id)
        return TaskMarkReadyResponseSchema(
            id=task_id,
            user_id=uuid4(),
            status=TaskStatus.READY_TO_QUEUE,
        )

    async def task_mark_reject(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkRejectResponseSchema:
        self.reject_ids.append(task_id)
        self.reject_telegram_ids.append(user_id)
        return TaskMarkRejectResponseSchema(
            id=task_id,
            user_id=uuid4(),
            status=TaskStatus.REJECT,
        )

    async def task_file_upload(
        self,
        task_id: UUID,
        *,
        typeof: FileType,
        filename: str,
        content: bytes,
        content_type: str | None = None,
    ) -> TaskFileUploadResponseSchema:
        _ = (typeof, filename, content, content_type)
        return TaskFileUploadResponseSchema(
            id=uuid4(),
            task_id=task_id,
            created_at=datetime.now(tz=UTC),
            updated_at=datetime.now(tz=UTC),
        )

    async def task_file_upload_telegram(
        self,
        task_id: UUID,
        payload: TaskFileUploadTelegramRequestSchema,
        *,
        user_id: int,
    ) -> TaskFileUploadTelegramResponseSchema:
        self.telegram_upload_ids.append(task_id)
        self.telegram_upload_payloads.append(payload)
        self.telegram_upload_user_ids.append(user_id)
        return TaskFileUploadTelegramResponseSchema(
            files=[
                TaskFileUploadResponseSchema(
                    id=uuid4(),
                    task_id=task_id,
                    created_at=datetime.now(tz=UTC),
                    updated_at=datetime.now(tz=UTC),
                )
            ]
        )

    async def user_register_telegram(
        self,
        payload: UserRegisterTelegramRequestSchema,
    ) -> UserRegisterResponseSchema:
        self.register_payloads.append(payload)
        return UserRegisterResponseSchema(
            id=uuid4(),
            provider_type="TELEGRAM",
            provider_id=str(payload.telegram_user_id),
            created_at=datetime.now(tz=UTC),
            updated_at=datetime.now(tz=UTC),
        )
