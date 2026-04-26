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
    start_seconds: float
    end_seconds: float

    def __post_init__(self) -> None:
        if isinstance(self.start_seconds, bool) or not isinstance(
            self.start_seconds, (int, float)
        ):
            raise TypeError("start_seconds must be a number")
        if isinstance(self.end_seconds, bool) or not isinstance(
            self.end_seconds, (int, float)
        ):
            raise TypeError("end_seconds must be a number")

        start_seconds = round(float(self.start_seconds), 1)
        end_seconds = round(float(self.end_seconds), 1)
        if start_seconds < 0:
            raise ValueError("start_seconds must be greater than or equal to 0")
        if end_seconds <= start_seconds:
            raise ValueError("end_seconds must be greater than start_seconds")

        object.__setattr__(self, "start_seconds", start_seconds)
        object.__setattr__(self, "end_seconds", end_seconds)


@dataclass(slots=True, frozen=True)
class TaskVideoJoiningParamsDTO:
    pass
