import uuid
from dataclasses import dataclass

from manager.application import types
from manager.domain.enums.task_type import TaskType


@dataclass(slots=True, frozen=True)
class TaskCreateDTO:
    user_id: uuid.UUID
    type: TaskType
    params: types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskNotifyDTO:  # TODO
    task_id: uuid.UUID
