import uuid
from dataclasses import dataclass
from datetime import datetime

from common.application import schemas as common_schemas
from common.application import types as common_types
from common.domain import enums as common_enums

from manager.domain import enums, types


@dataclass(slots=True, frozen=True)
class TaskCreateDTO:
    user_id: types.UserID
    type: common_enums.TaskType
    params: common_types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskStatusDTO:
    id: types.TaskID
    user_id: types.UserID
    status: common_enums.TaskStatus


@dataclass(slots=True, frozen=True)
class TaskListItemDTO:
    id: types.TaskID
    type: common_enums.TaskType
    status: common_enums.TaskStatus
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskUpdateStatusDTO:
    id: types.TaskID
    status: common_enums.TaskStatus
    error: str | None = None
    msg: str | None = None


@dataclass(slots=True, frozen=True)
class TaskUpdateStatusManyDTO:
    ids: list[types.TaskID]
    status: common_enums.TaskStatus
    error: str | None = None
    msg: str | None = None


@dataclass(slots=True, frozen=True)
class TaskFileCreateDTO:
    task_id: types.TaskID
    typeof: common_enums.FileType
    filename: str | None = None


@dataclass(slots=True, frozen=True)
class TaskFileCreateStorageDTO:
    id: uuid.UUID
    task_id: types.TaskID
    typeof: common_enums.FileType
    path: str  # S3 path
    filename: str


@dataclass(slots=True, frozen=True)
class TaskResultCreateDTO:
    task_id: types.TaskID
    path: str  # S3 path
    filename: str


@dataclass(slots=True, frozen=True)
class TaskResultDeliveryDTO:
    delivery_id: uuid.UUID
    task_result_id: uuid.UUID
    task_id: types.TaskID
    user_id: types.UserID
    channel: enums.TaskResultDeliveryChannel
    path: str  # S3 path
    filename: str


@dataclass(slots=True, frozen=True)
class TaskResultDeliveryCreateDTO:
    task_result_id: uuid.UUID
    channel: enums.TaskResultDeliveryChannel
    status: enums.TaskResultDeliveryStatus = enums.TaskResultDeliveryStatus.PENDING


@dataclass(slots=True, frozen=True)
class TaskResultDeliveryUpdateStatusDTO:
    ids: list[uuid.UUID]
    status: enums.TaskResultDeliveryStatus


@dataclass(slots=True, frozen=True)
class TaskFileUploadTelegramItemDTO:
    file_id: str
    typeof: common_enums.FileType
    filename: str | None = None


@dataclass(slots=True, frozen=True)
class TaskFileUploadTelegramDTO:
    task_id: types.TaskID
    files: list[TaskFileUploadTelegramItemDTO]


@dataclass(slots=True, frozen=True)
class TaskUpdateParamsDTO:
    id: types.TaskID
    params: common_types.ParamMap


@dataclass(slots=True, frozen=True)
class TaskFileAnalysisCreateDTO:
    task_file_id: uuid.UUID
    analysis_type: common_enums.FileAnalysisType
    status: common_enums.FileAnalysisStatus = (
        common_enums.FileAnalysisStatus.READY_TO_QUEUE
    )


@dataclass(slots=True, frozen=True)
class TaskFileAnalysisUpdateDTO:
    task_file_id: uuid.UUID
    analysis_type: common_enums.FileAnalysisType
    status: common_enums.FileAnalysisStatus
    payload: common_schemas.FileAnalysisResultUnion | None = None
    error: str | None = None
    msg: str | None = None
