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


class VideoFileAnalysisVideoStreamSchema(BaseModel):
    codec: str | None = None
    width: int | None = None
    height: int | None = None
    fps: float | None = None
    pix_fmt: str | None = None
    sample_aspect_ratio: str | None = None
    display_aspect_ratio: str | None = None


class VideoFileAnalysisAudioStreamSchema(BaseModel):
    codec: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    channel_layout: str | None = None
    bit_rate: int | None = None
    sample_fmt: str | None = None


class VideoFileAnalysisResultSchema(BaseModel):
    kind: enums.FileType = enums.FileType.VIDEO
    duration_seconds: float | None = None
    format_name: str | None = None
    format_long_name: str | None = None
    video_stream: VideoFileAnalysisVideoStreamSchema | None = None
    audio_stream: VideoFileAnalysisAudioStreamSchema | None = None


FileAnalysisResultUnion = VideoFileAnalysisResultSchema


class FileAnalysisProcessingSchema(BaseModel):
    task_id: uuid.UUID
    file_id: uuid.UUID
    file_type: enums.FileType
    file_path: str
    analysis_type: enums.FileAnalysisType


class FileAnalysisNotifySchema(BaseModel):
    task_id: uuid.UUID
    file_id: uuid.UUID
    file_type: enums.FileType
    analysis_type: enums.FileAnalysisType
    status: enums.FileAnalysisStatus
    error: str | None = None
    msg: str | None = None
    result: FileAnalysisResultUnion | None = None
