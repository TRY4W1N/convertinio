from dataclasses import dataclass

from common.domain.enums import VideoFormat


@dataclass(slots=True, frozen=True)
class VideoProcessingResultDTO:
    content: bytes
    fmt: VideoFormat
