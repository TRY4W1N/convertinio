import uuid
from dataclasses import dataclass

from manager.application import types
from manager.domain import enums


@dataclass(slots=True, frozen=True)
class TaskCreateDTO:
    user_id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskStatusDTO:
    id: uuid.UUID
    user_id: uuid.UUID
    status: enums.TaskStatus


@dataclass(slots=True, frozen=True)
class TaskUpdateStatusManyDTO:
    ids: list[uuid.UUID]
    status: enums.TaskStatus
    error: str | None = None
    msg: str | None = None


@dataclass(slots=True, frozen=True)
class FileTransferDTO:
    id: uuid.UUID
    typeof: str  # TODO TO ENUM?
    path: str


@dataclass(slots=True, frozen=True)
class TaskTransferDTO:
    id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap
    files: list[FileTransferDTO]


@dataclass(slots=True, frozen=True)
class TaskFileCreateDTO:
    user_id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM


@dataclass(slots=True, frozen=True)
class TaskFileCreateStorageDTO:
    id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM
    path: str  # S3 path


@dataclass(slots=True, frozen=True)
class TaskNotifyDTO:  # TODO
    task_id: uuid.UUID
