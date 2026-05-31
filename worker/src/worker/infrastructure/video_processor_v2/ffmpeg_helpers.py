import shlex
import subprocess
import uuid
from typing import TypeVar

import ffmpeg
from common.domain.enums import VideoFormat
from logs import get_logger

from worker.infrastructure.video_processor_v2.dto.video import (
    AudioStreamInfo,
    VideoInfo,
    VideoStreamInfo,
)

T = TypeVar("T")
logger = get_logger()


def int_or_default(v: int | None = None, default: int = 0) -> int:
    return int(v) if v is not None else default


def compare_target_with_current(
    *,
    current_params: VideoInfo,
    target_params: VideoInfo,
) -> bool:
    return _compare_video_streams(
        current=current_params.video_stream,
        target=target_params.video_stream,
    ) and _compare_audio_streams(
        current=current_params.audio_stream,
        target=target_params.audio_stream,
    )


def _compare_video_streams(
    *,
    current: VideoStreamInfo | None,
    target: VideoStreamInfo | None,
) -> bool:
    if current is None or target is None:
        return current is target
    return (
        current.width == target.width
        and current.height == target.height
        and current.pix_fmt == target.pix_fmt
        and current.fps == target.fps
        and current.sample_aspect_ratio == target.sample_aspect_ratio
        and current.display_aspect_ratio == target.display_aspect_ratio
    )


def _compare_audio_streams(
    *,
    current: AudioStreamInfo | None,
    target: AudioStreamInfo | None,
) -> bool:
    if current is None or target is None:
        return current is target
    return (
        current.sample_rate == target.sample_rate
        and current.channels == target.channels
        and current.channel_layout == target.channel_layout
    )


def is_horizontal(v: VideoStreamInfo) -> bool:
    if v.width is None or v.height is None:
        return True
    return (v.width / v.height) >= 1.0


def get_channels_from_two(main: VideoInfo, join: VideoInfo) -> tuple[int, str]:
    channel_layout_index = {
        "mono": 0,
        "stereo": 1,
        "2.1": 2,
        "3.0": 3,
        "3.0(back)": 4,
        "4.0": 5,
        "quad": 6,
        "quad(side)": 7,
        "5.0": 8,
        "5.0(side)": 9,
        "5.1": 10,
        "5.1(side)": 11,
        "6.0": 12,
        "6.0(front)": 13,
        "6.1": 14,
        "6.1(back)": 15,
        "6.1(front)": 16,
        "7.0": 17,
        "7.0(front)": 18,
        "7.1": 19,
        "7.1(wide)": 20,
        "7.1(wide-side)": 21,
    }

    if main.audio_stream is None and join.audio_stream is None:
        return (2, "stereo")

    better_channels = max(
        int(getattr(main.audio_stream, "channels", 0) or 0),
        int(getattr(join.audio_stream, "channels", 0) or 0),
    )

    main_cl_index = channel_layout_index.get(
        getattr(main.audio_stream, "channel_layout", None) or "stereo", 1
    )
    join_cl_index = channel_layout_index.get(
        getattr(join.audio_stream, "channel_layout", None) or "stereo", 1
    )

    better_idx = max(main_cl_index, join_cl_index)
    reverse_channel_layout_index = {v: k for k, v in channel_layout_index.items()}
    better_layout = reverse_channel_layout_index.get(better_idx, "stereo")

    return (better_channels, better_layout)


def pick_sample_rate(*values: int | None) -> int | None:
    valid = [v for v in values if v is not None and v != 0]
    if valid:
        return max(valid)
    return None


def parse_ratio_string_or_none(s: str | None = None) -> float | None:
    if not s:
        return None
    s = s.strip()
    if ":" in s:
        a, b = s.split(":")
        try:
            return float(a) / float(b)
        except Exception:
            return None
    if "/" in s:
        a, b = s.split("/")
        try:
            return float(a) / float(b)
        except Exception:
            return None
    try:
        return float(s)
    except Exception:
        return None


def effective_dar_float(
    width: int, height: int, sar: str | None = None, dar: str | None = None
) -> float:
    dar_val = parse_ratio_string_or_none(dar)
    if dar_val:
        return dar_val
    sar_val = parse_ratio_string_or_none(sar)
    if sar_val:
        return sar_val * (width / height)
    return width / height


def scaled_width_to_height(orig_w: int, orig_h: int, tgt_h: int) -> int:
    if orig_h == 0:
        return orig_w
    return int(round(orig_w * (tgt_h / orig_h)))


def pick_param_or_default(*values: T | None, default: T) -> T:
    for v in values:
        if v is not None:
            return v
    return default


def safe_fps(v: float | None = None) -> float | None:
    try:
        return float(v) if v is not None else None
    except Exception:
        return None


def safe_int(x: str | None = None) -> int | None:
    try:
        if x is None:
            return None
        return int(x)
    except Exception:
        return None


def safe_float_ratio(x: str | None = None) -> float | None:
    return parse_ratio_string_or_none(x)


def safe_float(x: str | int | float | None = None) -> float | None:
    try:
        if x is None:
            return None
        return float(x)
    except Exception:
        return None


def get_video_info(input_path: str) -> VideoInfo:
    try:
        info = ffmpeg.probe(input_path)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode("utf-8", errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffprobe failed for {input_path}:\n{msg}") from e

    video_info = VideoInfo()

    fmt = info.get("format", {}) or {}
    video_info.duration = safe_float(fmt.get("duration"))
    video_info.video_format = get_video_type(input_path=input_path)
    video_info.format_name = fmt.get("format_name")
    video_info.format_long_name = fmt.get("format_long_name")

    streams = info.get("streams", []) or []
    video_stream = None
    audio_stream = None
    if not streams:
        return video_info

    for s in streams:
        codec_type = s.get("codec_type")
        if codec_type == "video" and video_stream is None:
            if not video_info.duration:
                video_info.duration = safe_float(s.get("duration"))
            video_stream = VideoStreamInfo()
            video_stream.codec = s.get("codec_name")
            video_stream.width = safe_int(s.get("width"))
            video_stream.height = safe_int(s.get("height"))
            video_stream.pix_fmt = s.get("pix_fmt")
            video_stream.fps = safe_float_ratio(
                s.get("avg_frame_rate") or s.get("r_frame_rate")
            )
            video_stream.sample_aspect_ratio = s.get("sample_aspect_ratio")
            video_stream.display_aspect_ratio = s.get("display_aspect_ratio")

            video_info.video_stream = video_stream

        elif codec_type == "audio" and audio_stream is None:
            audio_stream = AudioStreamInfo()
            audio_stream.codec = s.get("codec_name")
            audio_stream.sample_rate = safe_int(s.get("sample_rate"))
            audio_stream.channels = safe_int(s.get("channels"))
            audio_stream.channel_layout = s.get("channel_layout")
            audio_stream.sample_fmt = s.get("sample_fmt")
            audio_stream.bit_rate = safe_int(s.get("bit_rate"))
            video_info.audio_stream = audio_stream
    return video_info


def get_video_type(input_path: str) -> VideoFormat:
    if not input_path:
        raise ValueError("Video path is absent")
    try:
        probe = ffmpeg.probe(input_path)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffprobe failed: {msg}") from e

    format_info = probe.get("format", {})
    format_names = format_info.get("format_name")
    if not format_names:
        raise ValueError("Unable to detect video format")

    format_tags = format_info.get("tags", {})
    if isinstance(format_tags, dict):
        major_brand = format_tags.get("major_brand")
        if major_brand in {"isom", "mp41", "mp42", "iso6", "avc1"}:
            return VideoFormat.MP4
        if major_brand in {"qt"}:
            return VideoFormat.MOV

    candidates = [name.strip() for name in format_names.split(",")]
    allowed = {v.value for v in VideoFormat}
    for candidate in candidates:
        if candidate in allowed:
            return VideoFormat(candidate)
    raise ValueError(f"Format is not allowed: {format_names}")


def _build_ffmpeg_log_context(
    *,
    task_id: uuid.UUID | None = None,
    task_type: str | None = None,
) -> dict[str, str]:
    context: dict[str, str] = {}
    if task_id is not None:
        context["task_id"] = str(task_id)
    if task_type is not None:
        context["task_type"] = task_type
    return context


def _log_ffmpeg_progress(message: str, log_context: dict[str, str]) -> None:
    message = message.strip()
    if not message:
        return
    logger.debug("FFmpeg progress", ffmpeg_message=message, **log_context)


def run_ffmpeg(
    stmt: ffmpeg.nodes.OutputStream,
    *,
    task_id: uuid.UUID | None = None,
    task_type: str | None = None,
) -> None:
    log_context = _build_ffmpeg_log_context(task_id=task_id, task_type=task_type)
    command = [str(part) for part in ffmpeg.compile(stmt)]
    logger.debug("Running ffmpeg command", command=shlex.join(command), **log_context)

    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
    except OSError as e:
        raise RuntimeError(f"ffmpeg failed to start: {e}") from e

    assert process.stderr is not None
    stderr_parts: list[str] = []
    message_parts: list[str] = []

    while True:
        char = process.stderr.read(1)
        if char == "" and process.poll() is not None:
            break
        if char == "":
            continue

        stderr_parts.append(char)
        if char in {"\n", "\r"}:
            _log_ffmpeg_progress("".join(message_parts), log_context)
            message_parts.clear()
        else:
            message_parts.append(char)

    _log_ffmpeg_progress("".join(message_parts), log_context)

    return_code = process.wait()
    if return_code != 0:
        stderr = "".join(stderr_parts).strip()
        raise RuntimeError(f"ffmpeg failed with exit code {return_code}: {stderr}")
