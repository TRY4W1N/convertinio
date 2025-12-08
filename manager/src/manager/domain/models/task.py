import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.application import types
from manager.domain.enums.task_status import TaskStatus
from manager.domain.enums.task_type import TaskType


@dataclass(slots=True, frozen=True)
class Task:
    id: uuid.UUID
    user_id: uuid.UUID
    type: TaskType
    params: types.ParamMap
    status: TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFile:
    id: uuid.UUID
    task_id: uuid.UUID
    content_type: str
    typeof: str  # TODO TO ENUM?
    path: str
    created_at: datetime
    updated_at: datetime
