from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TaskSubtitlingParamsDTO:
    font_size: int


@dataclass(slots=True, frozen=True)
class TaskCompressionParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskConvertationParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskVideoJoiningParamsDTO:
    pass


@dataclass(slots=True, frozen=True)
class TaskVideoCuttingParamsDTO:
    pass
