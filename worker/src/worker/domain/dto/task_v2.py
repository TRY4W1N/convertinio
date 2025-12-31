from dataclasses import dataclass

from worker.domain.enum.task import CompressLevel, VideoFormat


@dataclass(slots=True, frozen=True)
class TaskSubtitlingParamsDTO:
    font_size: int


@dataclass(slots=True, frozen=True)
class VideoProcessingResultDTO:
    content: bytes
    fmt: VideoFormat


@dataclass(slots=True, frozen=True)
class TaskCompressionParamsDTO:
    level: CompressLevel


@dataclass(slots=True, frozen=True)
class TaskConvertationParamsDTO:
    to_format: VideoFormat


@dataclass(slots=True, frozen=True)
class TaskVideoJoiningParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskVideoCuttingParamsDTO:
    pass
