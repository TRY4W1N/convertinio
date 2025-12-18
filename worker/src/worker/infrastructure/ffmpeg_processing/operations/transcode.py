import os
import uuid

import ffmpeg

from worker.src.worker.domain.dto.video import AudioParams, VideoParamsDTO
from worker.src.worker.infrastructure.ffmpeg_processing.args_builder import (
    get_audio_kwargs,
    get_video_kwargs,
)
from worker.src.worker.infrastructure.ffmpeg_processing.profiles import (
    normalize_profile_level,
)


def transcode_twice(
    *, tmp_in: str, workdir: str, current_vp: VideoParamsDTO, target_vp: VideoParamsDTO
) -> str:
    """
    Go through a video twice:
    1) The first time we gather the video statistic about frames,
    colors end so on and this time we DONT save the video
    2) The second time we use the statistic to use
    frames optimally and save quality of the video
    """
    filters, output_kwargs = get_video_kwargs(video_params=target_vp)
    if "b:v" not in output_kwargs:
        return transcode_once(
            tmp_in=tmp_in, workdir=workdir, current_vp=current_vp, target_vp=target_vp
        )
    output = os.path.join(
        workdir, f"{uuid.uuid4().hex}.tmp.{target_vp.video_params.video_format}"
    )

    passlog = os.path.join(workdir, f"x264_pass_{uuid.uuid4().hex}")

    target_duration = float(current_vp.video_params.video_duration)

    def process_streams(
        in_stream: ffmpeg.nodes.FilterableStream,
    ) -> tuple[ffmpeg.nodes.FilterableStream, ffmpeg.nodes.FilterableStream]:
        v = in_stream.video
        a = in_stream.audio

        for f, arg in filters:
            if isinstance(arg, tuple):
                v = v.filter(f, *arg)
            else:
                v = v.filter(f, arg)

        v = v.filter("setpts", "PTS-STARTPTS")
        v = v.filter("trim", duration=target_duration)

        a = a.filter("asetpts", "PTS-STARTPTS")
        a = a.filter("atrim", duration=target_duration)

        return v, a

    # First round
    try:
        inp = ffmpeg.input(tmp_in)
        v, a = process_streams(inp)

        pass1_kwargs = output_kwargs.copy()
        pass1_kwargs.update(
            {"pass": 1, "passlogfile": passlog, "an": None, "preset": "medium"}
        )

        stmt_1 = ffmpeg.output(
            v, os.devnull, **pass1_kwargs, format="null"
        ).overwrite_output()

        stmt_1.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        stderr = e.stderr.decode("utf-8", errors="ignore") if e.stderr else ""
        raise RuntimeError(f"Первый проход FFmpeg failed:\n{stderr}") from e

    # Second round
    try:
        inp = ffmpeg.input(tmp_in)
        v, a = process_streams(inp)

        audio_kwargs = get_audio_kwargs(video_params=target_vp)
        output_kwargs.update({"pass": 2, "passlogfile": passlog, "preset": "medium"})

        stmt_2 = ffmpeg.output(
            v, a, output, **output_kwargs, **audio_kwargs
        ).overwrite_output()

        stmt_2.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        if os.path.exists(output):
            os.remove(output)
        stderr = e.stderr.decode("utf-8", errors="ignore") if e.stderr else ""
        raise RuntimeError(f"Второй проход FFmpeg failed:\n{stderr}") from e

    finally:
        if os.path.exists(passlog):
            try:
                os.remove(passlog)
            except Exception as e:
                raise FileExistsError("Log file not found") from e

    return output


def transcode_once(
    *, tmp_in: str, workdir: str, current_vp: VideoParamsDTO, target_vp: VideoParamsDTO
) -> str:
    output = os.path.join(
        workdir, f"{uuid.uuid4().hex}.tmp.{target_vp.video_params.video_format}"
    )
    filters, output_kwargs = get_video_kwargs(video_params=target_vp)
    if output_kwargs.get("profile:v"):
        profile = output_kwargs["profile:v"]
    if output_kwargs.get("level"):
        level = output_kwargs["level"]

    profile, level = normalize_profile_level(
        vcodec=target_vp.video_params.vcodec, profile=profile, level=level
    )

    output_kwargs["level"] = level
    output_kwargs["profile:v"] = profile
    if isinstance(current_vp.audio_params, AudioParams):
        audio_kwrgs = get_audio_kwargs(video_params=target_vp)
        output_kwargs = output_kwargs | audio_kwrgs
    else:
        for k in ("acodec", "audio_bitrate", "ar", "ac", "channel_layout"):
            output_kwargs.pop(k, None)

    inp = ffmpeg.input(tmp_in)

    v = inp.video

    duration = float(current_vp.video_params.video_duration)

    v = v.filter("trim", duration=duration)
    v = v.filter("setpts", "PTS-STARTPTS")  # Reset Presentation Timestamp

    for f, arg in filters:
        if isinstance(arg, tuple):
            v = v.filter(f, *arg)
        else:
            v = v.filter(f, arg)

    a = inp.audio
    if current_vp.audio_params is not None and isinstance(
        current_vp.audio_params.acodec, str
    ):
        a = a.filter("atrim", duration=duration)
        a = a.filter("asetpts", "PTS-STARTPTS")  # Reset Presentation Timestamp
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
