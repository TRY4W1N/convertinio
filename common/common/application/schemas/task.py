import uuid
from datetime import datetime

from pydantic import BaseModel

from common.application import types
from common.domain import enums


class FileProcessingSchema(BaseModel):
    id: uuid.UUID
    typeof: enums.FileType
    path: str
    created_at: datetime


class TaskProcessingSchema(BaseModel):
    id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap
    files: list[FileProcessingSchema]


class TaskSubtitlingResultSchema(BaseModel):
    video_path: str


class TaskCompressionResultSchema(BaseModel):
    video_path: str


class TaskConvertationResultSchema(BaseModel):
    video_path: str


class TaskVideoJoiningResultSchema(BaseModel):
    video_path: str


class TaskVideoCuttingResultSchema(BaseModel):
    video_path: str


TaskNotifyResultUnion = (
    TaskSubtitlingResultSchema
    | TaskCompressionResultSchema
    | TaskConvertationResultSchema
    | TaskVideoJoiningResultSchema
    | TaskVideoCuttingResultSchema
)


class TaskNotifyResult(BaseModel):
    id: uuid.UUID
    type: enums.TaskType
    status: enums.TaskStatus
    error: str | None = None
    msg: str | None = None
    result: TaskNotifyResultUnion | None = None
