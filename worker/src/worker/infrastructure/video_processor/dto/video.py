from dataclasses import dataclass


@dataclass
class AudioParams:
    audio_duration: float | None = None
    audio_bitrate: str | None = None
    acodec: str | None = None
    ar: str | None = None  # sample_rate
    channel_layout: str | None = None


@dataclass
class VideoParams:
    video_format: str
    video_duration: float
    width: int
    height: int
    pix_fmt: str
    vcodec: str
    r: str  # r_frame_rate
    avg_r: str  # avg_frame_rate
    nb_frames: int

    video_bitrate: str | None = None
    profile: str | None = None  # coding toolkit
    level: str | None = None  # performance limitations
    has_b_frames: bool | None = None
    sample_aspect_ratio: str | None = None
    aspect: str | None = None
    codec_name: str | None = None
