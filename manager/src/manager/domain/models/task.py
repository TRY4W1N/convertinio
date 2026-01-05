import uuid
from dataclasses import dataclass
from datetime import datetime

from common.application import types as common_types
from common.domain import enums

from manager.domain import types
from manager.domain.enums import TaskResultStatus


@dataclass(slots=True, frozen=True)
class Task:
    id: types.TaskID
    user_id: types.UserID
    type: enums.TaskType
    params: common_types.ParamMap
    status: enums.TaskStatus
    error: str | None  # TODO TO ENUM?
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFile:
    id: uuid.UUID
    task_id: types.TaskID
    typeof: enums.FileType
    path: str
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskResult:
    task_id: types.TaskID
    path: str
    status: TaskResultStatus
    created_at: datetime
    updated_at: datetime
