import uuid
from dataclasses import dataclass

from manager.application import types


@dataclass(slots=True, frozen=True)
class TaskCreateDTO:
    user_id: uuid.UUID
    type: str  # TODO USAGE COMMON ENUM
    params: types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskNotifyDTO:  # TODO
    task_id: uuid.UUID
