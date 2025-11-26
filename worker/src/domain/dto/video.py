from dataclasses import dataclass


@dataclass
class VideoParamsDTO:
    video_format: str | None = None
    video_duration: float | None = None
    width: float | None = None
    height: float | None = None
    pixels: str | None = None
    video_bit_rate: str | None = None
    video_codec: str | None = None
    avg_frame_rate: str | None = None
    nb_frames: str | None = None
    sample_aspect_ratio: str | None = None
    display_aspect_ratio: str | None = None

    audio_duration: float | None = None
    audio_bit_rate: str | None = None
    audio_codec: str | None = None
    sample_rate: str | None = None
    channel_layout: str | None = None
