from dataclasses import field
from datetime import datetime
from typing import Any
from uuid import UUID

from common.domain.enums import FileType, TaskStatus, TaskType
from pydantic import BaseModel

TaskParamValue = str | int | float | list[str] | list[int] | list[float]


class ValidationError(BaseModel):
    loc: list[str | int]
    msg: str
    type: str
    input: Any | None = None  # noqa: ANN401


class HTTPValidationError(BaseModel):
    detail: list[ValidationError] | None = None


class ValidationErrorItemSchema(BaseModel):
    loc: list[str | int]
    msg: str
    type: str
    input: Any | None = None  # noqa: ANN401


class ValidationErrorResponseSchema(BaseModel):
    detail: list[ValidationErrorItemSchema]


class ErrorResponseSchema(BaseModel):
    code: str


class TaskCreateRequestSchema(BaseModel):
    type: TaskType
    params: dict[str, TaskParamValue] = field(default_factory=dict)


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


class TaskFileUploadTelegramItemSchema(BaseModel):
    file_type: FileType
    file_id: str
    filename: str | None = None


class TaskFileUploadTelegramRequestSchema(BaseModel):
    files: list[TaskFileUploadTelegramItemSchema]


class TaskFileUploadTelegramResponseSchema(BaseModel):
    files: list[TaskFileUploadResponseSchema]


class UserRegisterTelegramRequestSchema(BaseModel):
    telegram_user_id: int
    username: str


class UserRegisterResponseSchema(BaseModel):
    id: UUID
    provider_type: str
    provider_id: str
    created_at: datetime
    updated_at: datetime
