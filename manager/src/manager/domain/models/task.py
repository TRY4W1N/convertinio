import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.application import types


@dataclass(slots=True, frozen=True)
class Task:
    id: uuid.UUID
    user_id: uuid.UUID
    type: str  # TODO TO ENUM?
    params: types.ParamMap
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFile:
    id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM?
    path: str  # S3 path
    created_at: datetime
    updated_at: datetime
