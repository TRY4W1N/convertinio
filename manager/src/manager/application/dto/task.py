import uuid
from dataclasses import dataclass

from common.application import types as common_types
from common.domain import enums

from manager.domain import types
from manager.domain.enums import TaskResultStatus


@dataclass(slots=True, frozen=True)
class TaskCreateDTO:
    user_id: types.UserID
    type: enums.TaskType
    params: common_types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskStatusDTO:
    id: types.TaskID
    user_id: types.UserID
    status: enums.TaskStatus


@dataclass(slots=True, frozen=True)
class TaskUpdateStatusDTO:
    id: types.TaskID
    status: enums.TaskStatus
    error: str | None = None
    msg: str | None = None


@dataclass(slots=True, frozen=True)
class TaskUpdateStatusManyDTO:
    ids: list[types.TaskID]
    status: enums.TaskStatus
    error: str | None = None
    msg: str | None = None


@dataclass(slots=True, frozen=True)
class TaskFileCreateDTO:
    task_id: types.TaskID
    typeof: enums.FileType


@dataclass(slots=True, frozen=True)
class TaskFileCreateStorageDTO:
    id: uuid.UUID
    task_id: types.TaskID
    typeof: enums.FileType
    path: str  # S3 path


@dataclass(slots=True, frozen=True)
class TaskResultCreateDTO:
    task_id: types.TaskID
    path: str  # S3 path
    status: TaskResultStatus = TaskResultStatus.CREATED


@dataclass(slots=True, frozen=True)
class TaskResultTelegramSendDTO:
    task_id: types.TaskID
    user_id: types.UserID
    path: str  # S3 path


@dataclass(slots=True, frozen=True)
class TaskResultKeyDTO:
    task_id: types.TaskID
    path: str  # S3 path


@dataclass(slots=True, frozen=True)
class TaskResultUpdateStatusDTO:
    items: list[TaskResultKeyDTO]
    status: TaskResultStatus


@dataclass(slots=True, frozen=True)
class TaskFileUploadTelegramItemDTO:
    file_id: str
    typeof: enums.FileType


@dataclass(slots=True, frozen=True)
class TaskFileUploadTelegramDTO:
    task_id: types.TaskID
    files: list[TaskFileUploadTelegramItemDTO]
