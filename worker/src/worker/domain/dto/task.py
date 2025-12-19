import datetime
import time
from dataclasses import dataclass, field

from worker.domain.enum.task import CompressLevel


@dataclass(slots=True, frozen=True)
class TaskConvertParamsDTO:
    from_fmt: str
    to_fmt: str


@dataclass(slots=True, frozen=True)
class TaskCuttingParamsDTO:
    start_time: datetime.timedelta
    end_time: datetime.timedelta


@dataclass(slots=True, frozen=True)
class TaskCompressParamsDTO:
    compress_level: CompressLevel


@dataclass(slots=True, frozen=True)
class TaskSubtitlesParamsDTO:
    srt_bytes: bytes
    # color: str # in format &HAABBGGRR&
    # size: int
    # style: str


@dataclass
class VideoRefDTO:
    video_bytes: bytes
    order: int
    timestamp: float = field(default_factory=time.time)


@dataclass
class TaskJoiningParamsDTO:
    videos: list[VideoRefDTO]
    save_quality: bool


TaskParams = (
    TaskJoiningParamsDTO
    | TaskSubtitlesParamsDTO
    | TaskCompressParamsDTO
    | TaskCuttingParamsDTO
    | TaskConvertParamsDTO
)
