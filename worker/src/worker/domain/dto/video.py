from pydantic import BaseModel


class AudioParams(BaseModel):
    audio_duration: float | None = None
    audio_bitrate: str | None = None
    acodec: str | None = None
    ar: str | None = None  # sample_rate
    channel_layout: str | None = None


class VideoParams(BaseModel):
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
    profile: str | None = None
    level: str | None = None
    has_b_frames: bool | None = None
    sample_aspect_ratio: str | None = None
    aspect: str | None = None
    codec_name: str | None = None

    class Config:
        arbitrary_types_allowed = True


class VideoParamsDTO(BaseModel):
    video_params: VideoParams
    audio_params: AudioParams | None = None
