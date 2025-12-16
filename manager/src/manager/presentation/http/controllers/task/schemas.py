import uuid
from datetime import datetime

from common.application import types
from common.domain import enums
from pydantic import BaseModel

from manager.application import dto
from manager.domain import models


class TaskCreateResponseSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime

    @classmethod
    def from_model(cls, model: models.Task) -> "TaskCreateResponseSchema":
        return TaskCreateResponseSchema(
            id=model.id,
            user_id=model.user_id,
            created_at=model.created_at,
        )


class TaskCreateRequestSchema(BaseModel):
    type: enums.TaskType
    params: types.ParamMap

    def to_dto(self, user_id: uuid.UUID) -> dto.TaskCreateDTO:
        return dto.TaskCreateDTO(user_id=user_id, type=self.type, params=self.params)


class TaskGetResponseSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap
    status: enums.TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.Task) -> "TaskGetResponseSchema":
        return TaskGetResponseSchema(
            id=model.id,
            user_id=model.user_id,
            type=model.type,
            params=model.params,
            status=model.status,
            error=model.error,
            msg=model.msg,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskFileUploadRequestSchema(BaseModel):
    typeof: str  # TODO TO ENUM

    def to_dto(self, user_id: uuid.UUID, task_id: uuid.UUID) -> dto.TaskFileCreateDTO:
        return dto.TaskFileCreateDTO(
            user_id=user_id, task_id=task_id, typeof=self.typeof
        )


class TaskFileUploadResponseSchema(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.TaskFile) -> "TaskFileUploadResponseSchema":
        return TaskFileUploadResponseSchema(
            id=model.id,
            task_id=model.task_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskMarkReadyResponseSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: enums.TaskStatus

    @classmethod
    def from_dto(cls, obj: dto.TaskStatusDTO) -> "TaskMarkReadyResponseSchema":
        return TaskMarkReadyResponseSchema(
            id=obj.id, user_id=obj.user_id, status=obj.status
        )


class TaskMarkRejectResponseSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    status: enums.TaskStatus

    @classmethod
    def from_dto(cls, obj: dto.TaskStatusDTO) -> "TaskMarkRejectResponseSchema":
        return TaskMarkRejectResponseSchema(
            id=obj.id, user_id=obj.user_id, status=obj.status
        )
