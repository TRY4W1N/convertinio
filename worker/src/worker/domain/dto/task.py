import datetime
from dataclasses import dataclass

from worker.src.worker.domain.enum.task import CompressLevel, VideoFormat


@dataclass
class TaskConvertParamsDTO:
    from_fmt: VideoFormat
    to_fmt: VideoFormat


@dataclass
class TaskCuttingParamsDTO:
    start_time: datetime.timedelta
    end_time: datetime.timedelta


@dataclass
class TaskCompressParamsDTO:
    compress_level: CompressLevel


@dataclass
class TaskSubtitlesParamsDTO:
    srt_bytes: bytes


@dataclass
class VideoRefDTO:
    video_bytes: bytes
    order: int


@dataclass
class TaskJoiningParamsDTO:
    videos: list[VideoRefDTO]
    save_quality: bool | None = None


@dataclass
class TaskDTO:
    task: (
        TaskJoiningParamsDTO
        | TaskSubtitlesParamsDTO
        | TaskCompressParamsDTO
        | TaskCuttingParamsDTO
        | TaskConvertParamsDTO
    )
