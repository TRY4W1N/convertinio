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
    info_bytes: bytes
    font_name: str = "Arial"
    font_size: int = 20
    primary_color: str = "&H00FFFFFF"  # AABBGGRR
    outline_color: str = "&H00000000"
    border_style: int = 1  # 1 = outline
    outline: int = 2
    shadow: int = 0
    alignment: int = 2  # bottom-center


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
