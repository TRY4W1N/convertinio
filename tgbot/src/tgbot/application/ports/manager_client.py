from typing import Protocol
from uuid import UUID

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileUploadTelegramRequestSchema,
    TaskFileUploadTelegramResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
)


class ManagerClientProtocol(Protocol):
    async def task_create(
        self,
        payload: TaskCreateRequestSchema,
        *,
        user_id: int,
    ) -> TaskCreateResponseSchema: ...

    async def task_get(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskGetResponseSchema: ...

    async def task_mark_ready(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkReadyResponseSchema: ...

    async def task_mark_reject(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkRejectResponseSchema: ...

    async def task_file_upload_telegram(
        self,
        task_id: UUID,
        payload: TaskFileUploadTelegramRequestSchema,
        *,
        user_id: int,
    ) -> TaskFileUploadTelegramResponseSchema: ...

    async def user_register_telegram(
        self,
        payload: UserRegisterTelegramRequestSchema,
    ) -> UserRegisterResponseSchema: ...
