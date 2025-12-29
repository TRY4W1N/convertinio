from datetime import datetime
from uuid import UUID

from common.domain.enums import TaskStatus, TaskType
from pydantic import BaseModel

TaskParamValue = str | int | float | list[str] | list[int] | list[float]


class ValidationError(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class HTTPValidationError(BaseModel):
    detail: list[ValidationError] | None = None


class TaskCreateRequestSchema(BaseModel):
    type: TaskType
    params: dict[str, TaskParamValue]


class TaskCreateResponseSchema(BaseModel):
    id: UUID
    user_id: UUID
    created_at: datetime


class TaskGetResponseSchema(BaseModel):
    id: UUID
    user_id: UUID
    type: TaskType
    params: dict[str, TaskParamValue]
    status: TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime


class TaskMarkReadyResponseSchema(BaseModel):
    id: UUID
    user_id: UUID
    status: TaskStatus


class TaskMarkRejectResponseSchema(BaseModel):
    id: UUID
    user_id: UUID
    status: TaskStatus


class TaskFileUploadResponseSchema(BaseModel):
    id: UUID
    task_id: UUID
    created_at: datetime
    updated_at: datetime


class UserRegisterTelegramRequestSchema(BaseModel):
    telegram_user_id: int
    username: str


class UserRegisterResponseSchema(BaseModel):
    id: UUID
    provider_type: str
    provider_id: str
    created_at: datetime
    updated_at: datetime
