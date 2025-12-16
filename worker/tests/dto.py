from dataclasses import dataclass

from worker.src.domain.enum.enum import VideoFormat


@dataclass
class VideoParamertsTestDTO:
    video_format: VideoFormat | None = None
    fps: int | None = None
    height: int | None = None
    width: int | None = None
    duration: int | None = None
    is_silent: bool | None = None
