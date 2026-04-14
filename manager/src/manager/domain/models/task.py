import uuid
from dataclasses import dataclass
from datetime import datetime

from common.application import schemas as common_schemas
from common.application import types as common_types
from common.domain import enums as common_enums

from manager.domain import enums, types


@dataclass(slots=True, frozen=True)
class Task:
    id: types.TaskID
    user_id: types.UserID
    type: common_enums.TaskType
    params: common_types.ParamMap
    status: common_enums.TaskStatus
    error: str | None  # TODO TO ENUM?
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFile:
    id: uuid.UUID
    task_id: types.TaskID
    typeof: common_enums.FileType
    path: str
    filename: str
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskFileAnalysis:
    id: uuid.UUID
    task_id: types.TaskID
    file_id: uuid.UUID
    file_type: common_enums.FileType
    analysis_type: common_enums.FileAnalysisType
    status: common_enums.FileAnalysisStatus
    payload: common_schemas.FileAnalysisResultUnion | None
    error: str | None
    msg: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskResult:
    id: uuid.UUID
    task_id: types.TaskID
    path: str
    filename: str
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True, frozen=True)
class TaskResultDelivery:
    id: uuid.UUID
    task_result_id: uuid.UUID
    channel: enums.TaskResultDeliveryChannel
    status: enums.TaskResultDeliveryStatus
    created_at: datetime
    updated_at: datetime
