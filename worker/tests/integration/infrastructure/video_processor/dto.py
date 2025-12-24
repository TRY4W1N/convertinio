from dataclasses import dataclass


@dataclass
class VideoParametersTestDTO:
    video_format: str
    fps: int
    height: int
    width: int
    duration: int
    is_silent: bool
