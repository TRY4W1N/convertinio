from dataclasses import dataclass
from typing import Any, Union
from worker.src.enum.enum import VideoPreset, WorkerTask


@dataclass
class TaskConvertParamsDTO:
    from_fmt: str
    to_fmt: str

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.CONVERTATION


@dataclass
class TaskCuttingParamsDTO:
    cut_from: float
    cut_to: float

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.VIDEO_CUTTING


@dataclass
class TaskCompressParamsDTO:
    crf: int | None = None          # 0–51
    bitrate: str | None = None      # "1000k"
    preset: VideoPreset | None = None       # "ultrafast" - "veryslow"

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
    video_bytes: bytes

    @property
    def task(self) -> WorkerTask:
        return WorkerTask.VIDEO_JOINING


@dataclass
class TaskDTO:
    task: Union[TaskJoiningParamsDTO, TaskSubtitlesParamsDTO, TaskCompressParamsDTO, TaskCuttingParamsDTO, TaskConvertParamsDTO]