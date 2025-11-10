from dataclasses import dataclass
from typing import Union
from src.enum.enum import WorkerTask


@dataclass
class TaskConvertParamsDTO:
    from_fmt: str
    to_fmt: str

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.CONVERTATION


@dataclass
class TaskCuttingParamsDTO:
    intervals: list[tuple[float, float]] 

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.VIDEO_CUTTING


@dataclass
class TaskCompressParamsDTO:
    crf: int | None = None          # 0–51
    bitrate: str | None = None      # "1000k"
    preset: str | None = None       # "fast", "slow"

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.COMPRESSION 


@dataclass
class SubtitleLineDTO:
    start: float
    end: float
    text: str

@dataclass
class TaskSubtitlesParamsDTO:
    lines: list[SubtitleLineDTO]

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.SUBTITLING

@dataclass
class TaskJoiningParamsDTO:
    order: int      
    video_id: str 

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.VIDEO_JOINING


@dataclass
class TaskListDTO:
    tasks: list[Union[TaskJoiningParamsDTO, TaskSubtitlesParamsDTO, TaskCompressParamsDTO, TaskCuttingParamsDTO, TaskConvertParamsDTO]]