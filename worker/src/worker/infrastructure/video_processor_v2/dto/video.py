from dataclasses import dataclass

from common.domain.enums.video_format import VideoFormat


@dataclass(slots=True)
class VideoStreamInfo:
    codec: str | None = None
    width: int | None = None
    height: int | None = None
    pix_fmt: str | None = None
    fps: float | None = None

    sample_aspect_ratio: str | None = None
    display_aspect_ratio: str | None = None


@dataclass(slots=True)
class AudioStreamInfo:
    codec: str | None = None
    sample_rate: int | None = None
    channels: int | None = None
    channel_layout: str | None = None
    sample_fmt: str | None = None
    bit_rate: int | None = None


@dataclass(slots=True)
class VideoInfo:
    duration: float | None = None
    video_format: VideoFormat | None = None
    format_name: str | None = None
    format_long_name: str | None = None

    video_stream: VideoStreamInfo | None = None
    audio_stream: AudioStreamInfo | None = None
