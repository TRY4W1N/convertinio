from dataclasses import dataclass

from worker.src.worker.domain.enum.task import VideoFormat


@dataclass
class VideoParamertsTestDTO:
    video_format: VideoFormat
    fps: int
    height: int
    width: int
    duration: int
    is_silent: bool
