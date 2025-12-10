import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.application import types
from manager.domain import enums


@dataclass(slots=True, frozen=True)
class Task:
    id: uuid.UUID
    user_id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap
    status: enums.TaskStatus
    error: str | None  # TODO TO ENUM?
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFile:
    id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM?
    path: str
    created_at: datetime
    updated_at: datetime
