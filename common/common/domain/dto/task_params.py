from dataclasses import dataclass

from common.domain.enums import CompressLevel, VideoFormat


@dataclass(slots=True, frozen=True)
class TaskSubtitlingParamsDTO:
    font_size: int

    def __post_init__(self) -> None:
        if isinstance(self.font_size, bool) or not isinstance(self.font_size, int):
            raise TypeError("font_size must be an integer")
        if not 1 <= self.font_size <= 100:
            raise ValueError("font_size must be between 1 and 100")


@dataclass(slots=True, frozen=True)
class TaskCompressionParamsDTO:
    level: CompressLevel

    def __post_init__(self) -> None:
        if not isinstance(self.level, CompressLevel):
            raise TypeError("level must be a CompressLevel")


@dataclass(slots=True, frozen=True)
class TaskConvertationParamsDTO:
    to_format: VideoFormat

    def __post_init__(self) -> None:
        if not isinstance(self.to_format, VideoFormat):
            raise TypeError("to_format must be a VideoFormat")


@dataclass(slots=True, frozen=True)
class TaskVideoCuttingParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskVideoJoiningParamsDTO:
    pass
