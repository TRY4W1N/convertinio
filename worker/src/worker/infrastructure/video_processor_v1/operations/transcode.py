import os
import uuid
from typing import Any

import ffmpeg

from worker.infrastructure.video_processor_v1.args_builder import (
    get_audio_kwargs,
    get_video_kwargs,
)
from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams
from worker.infrastructure.video_processor_v1.profiles import (
    normalize_profile_level,
)


def process_streams(
    in_stream: ffmpeg.nodes.FilterableStream,
    filters: list[tuple[str, Any]],
    duration: float,
) -> tuple[ffmpeg.nodes.FilterableStream, ffmpeg.nodes.FilterableStream]:
    v = in_stream.video
    a = in_stream.audio

    for f, arg in filters:
        if isinstance(arg, tuple):
            v = v.filter(f, *arg)
        else:
            v = v.filter(f, arg)

    v = v.filter("setpts", "PTS-STARTPTS")
    v = v.filter("trim", duration=duration)

    a = a.filter("asetpts", "PTS-STARTPTS")
    a = a.filter("atrim", duration=duration)

    return v, a


def transcode_twice(
    *,
    tmp_in: str,
    workdir: str,
    current_vp: VideoParams,
    target_vp: VideoParams,
    current_ap: AudioParams | None,
    target_ap: AudioParams | None,
) -> str:
    filters, base_video_kwargs = get_video_kwargs(video_params=target_vp)

    output = os.path.join(workdir, f"{uuid.uuid4().hex}.tmp.{target_vp.video_format}")
    passlog = os.path.join(workdir, f"x264_pass_{uuid.uuid4().hex}")

    duration = float(current_vp.video_duration)

    # First round
    pass1_kwargs = base_video_kwargs.copy()
    pass1_kwargs.update(
        {"pass": 1, "passlogfile": passlog, "preset": "medium", "an": None}
    )

    try:
        inp = ffmpeg.input(tmp_in)
        v, _ = process_streams(in_stream=inp, filters=filters, duration=duration)

        stmt1 = ffmpeg.output(
            v, os.devnull, **pass1_kwargs, format=target_vp.video_format
        ).overwrite_output()
        stmt1.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8", errors="ignore") if e.stderr else ""
        raise RuntimeError(f"First round transcode FFmpeg failed:\n{stderr}") from e

    # Second round
    pass2_kwargs = base_video_kwargs.copy()
    pass2_kwargs.update({"pass": 2, "passlogfile": passlog, "preset": "medium"})

    if target_ap is not None:
        pass2_kwargs |= get_audio_kwargs(audio_params=target_ap)

    try:
        inp = ffmpeg.input(tmp_in)
        v, a = process_streams(in_stream=inp, filters=filters, duration=duration)

        stmt2 = ffmpeg.output(v, a, output, **pass2_kwargs).overwrite_output()
        stmt2.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8", errors="ignore") if e.stderr else ""
        raise RuntimeError(f"Second round transcode FFmpeg failed:\n{stderr}") from e
    return output


def transcode_once(
    *,
    tmp_in: str,
    workdir: str,
    current_vp: VideoParams,
    target_vp: VideoParams,
    target_ap: AudioParams | None,
    current_ap: AudioParams | None,
) -> str:
    output = os.path.join(workdir, f"{uuid.uuid4().hex}.tmp.{target_vp.video_format}")
    filters, output_kwargs = get_video_kwargs(video_params=target_vp)
    profile: str | None = output_kwargs.get("profile:v")
    level: str | None = output_kwargs.get("level")

    profile, level = normalize_profile_level(
        vcodec=target_vp.vcodec, profile=profile, level=level
    )

    output_kwargs["level"] = level
    output_kwargs["profile:v"] = profile
    if isinstance(current_ap, AudioParams):
        audio_kwrgs = get_audio_kwargs(audio_params=current_ap)
        output_kwargs = output_kwargs | audio_kwrgs
    else:
        for k in ("acodec", "audio_bitrate", "ar", "ac", "channel_layout"):
            output_kwargs.pop(k, None)

    inp = ffmpeg.input(tmp_in)
    duration = float(current_vp.video_duration)

    v, a = process_streams(in_stream=inp, filters=filters, duration=duration)

    output_kwargs.pop("vframes", None)
    cmd = ffmpeg.output(v, a, output, **output_kwargs)
    try:
        cmd.run(capture_stdout=True, capture_stderr=True)
    except ffmpeg.Error as e:
        stderr = (
            e.stderr.decode("utf-8", errors="ignore") if hasattr(e, "stderr") else ""
        )
        raise RuntimeError(f"FFmpeg failed:\n{stderr}") from e
    return output
