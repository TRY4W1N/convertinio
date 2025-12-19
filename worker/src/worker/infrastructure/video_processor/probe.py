import ffmpeg

from worker.infrastructure.dto.video import AudioParams, VideoParams


def get_video_params(*, video_path: str) -> VideoParams:
    try:
        video_info = ffmpeg.probe(filename=video_path)
    except ffmpeg.Error as e:
        raise ValueError(f"Could not probe video: {e}") from e

    video_stream = None

    for stream in video_info.get("streams", []):
        if stream.get("codec_type") == "video":
            video_stream = stream

    if not video_stream:
        raise ValueError("No video stream found")

    raw_level = video_stream.get("level")
    if raw_level is not None:
        level = str(raw_level)
    else:
        level = None

    video_data = {
        "video_format": video_path.split(".")[-1].lower(),
        "video_duration": float(video_stream.get("duration", 0)),
        "width": int(video_stream.get("width", 0)),
        "height": int(video_stream.get("height", 0)),
        "pix_fmt": video_stream.get("pix_fmt", "yuv420p"),
        "vcodec": video_stream.get("codec_name", "unknown"),
        "r": video_stream.get("r_frame_rate", "0/0"),
        "avg_r": video_stream.get("avg_frame_rate", "0/0"),
        "nb_frames": int(video_stream.get("nb_frames", 0)),
        "video_bitrate": video_stream.get("bit_rate"),
        "profile": video_stream.get("profile"),
        "level": level,  # Уже строка
        "has_b_frames": bool(int(video_stream.get("has_b_frames", 0))),
        "sample_aspect_ratio": video_stream.get("sample_aspect_ratio"),
        "aspect": video_stream.get("display_aspect_ratio"),
        "codec_name": video_stream.get("codec_name"),
    }

    video_params = VideoParams(**video_data)
    return video_params


def get_audio_params(*, video_path: str) -> AudioParams | None:
    try:
        video_info = ffmpeg.probe(filename=video_path)
    except ffmpeg.Error as e:
        raise ValueError(f"Could not probe video: {e}") from e

    for stream in video_info.get("streams", []):
        if stream.get("codec_type") == "audio":
            audio_stream = stream
            break

    if not audio_stream:
        return None

    audio_data = {
        "audio_duration": float(audio_stream.get("duration", 0)),
        "audio_bitrate": audio_stream.get("bit_rate"),
        "acodec": audio_stream.get("codec_name"),
        "ar": audio_stream.get("sample_rate"),
        "channel_layout": audio_stream.get("channel_layout"),
    }
    return AudioParams(**audio_data)
