import uuid
from datetime import datetime

from pydantic import BaseModel

from manager.application import dto, types
from manager.domain import models


class TaskSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    params: types.ParamMap
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.Task) -> "TaskSchema":
        return TaskSchema(
            id=model.id,
            user_id=model.user_id,
            params=model.params,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class TaskCreateSchema(BaseModel):
    type: str
    params: types.ParamMap

    def to_dto(self, user_id: uuid.UUID) -> dto.TaskCreateDTO:
        return dto.TaskCreateDTO(user_id=user_id, type=self.type, params=self.params)
