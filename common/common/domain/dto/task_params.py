from dataclasses import dataclass

from common.domain.enums import CompressLevel, VideoFormat


@dataclass(slots=True, frozen=True)
class TaskSubtitlingParamsDTO:
    font_size: int


@dataclass(slots=True, frozen=True)
class TaskCompressionParamsDTO:
    level: CompressLevel


@dataclass(slots=True, frozen=True)
class TaskConvertationParamsDTO:
    to_format: VideoFormat


@dataclass(slots=True, frozen=True)
class TaskVideoCuttingParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskVideoJoiningParamsDTO:
    video_list: list[str]
