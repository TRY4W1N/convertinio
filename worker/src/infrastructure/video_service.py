import os
import uuid
from datetime import timedelta
from typing import Any

import ffmpeg
import magic
from worker.src.domain.dto.video import AudioParams, VideoParams, VideoParamsDTO
from worker.src.domain.enum.enum import CompressLevel, VideoFormat
from worker.src.infrastructure.const import (
    allowed_profiles_levels,
    default_profiles_levels,
    mime_to_ext,
)


def get_video_type(*, video_bytes: bytes) -> tuple[str, str]:
    if video_bytes is None:
        raise ValueError("Video is absent")
    mime = magic.from_buffer(buffer=video_bytes, mime=True)
    main, _, video_mime = mime.partition("/")

    if main != "video":
        raise ValueError("Not a video file")

    if mime_to_ext[video_mime]:
        video_format = mime_to_ext[video_mime]

    if video_format not in VideoFormat.__members__.values():
        raise ValueError("Format is not allowed")

    return main, video_format


def get_video_kwargs(
    video_params: VideoParamsDTO,
) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    filters = []
    output_kwargs = {}

    vp = video_params.video_params

    output_kwargs["vcodec"] = vp.vcodec

    if vp.video_bitrate:
        bitrate = vp.video_bitrate
        output_kwargs.update(
            {
                "b:v": bitrate,
                "maxrate": bitrate,
                "minrate": bitrate,
                "bufsize": f"{int(bitrate) * 2}",
            }
        )

    if vp.pix_fmt:
        output_kwargs["pix_fmt"] = vp.pix_fmt

    if vp.r:
        try:
            if "/" in vp.r:
                "if fps format str = 180/30"
                num, den = map(int, vp.r.split("/"))
                fps = num / den if den != 0 else 0
            else:
                fps = float(vp.r)
            output_kwargs["r"] = str(int(fps))
        except Exception as e:
            raise ValueError(f"cant get fps from video params {e=}") from e

    if vp.has_b_frames is not None:
        output_kwargs["bf"] = str(int(vp.has_b_frames))

    if vp.profile:
        output_kwargs["profile:v"] = vp.profile

    if vp.level:
        output_kwargs["level"] = vp.level

    if vp.width and vp.height:
        filters.append(("scale", f"{vp.width} {vp.height}"))

    if vp.aspect:
        filters.append(("setdar", vp.aspect.replace(":", "/")))

    if vp.sample_aspect_ratio:
        filters.append(("setsar", vp.sample_aspect_ratio.replace(":", "/")))

    return filters, output_kwargs


def get_audio_kwargs(video_params: VideoParamsDTO) -> dict[str, Any]:
    kwargs = {}

    if video_params.audio_params:
        ap = video_params.audio_params

        if ap.acodec:
            kwargs["acodec"] = ap.acodec
        if ap.audio_bitrate:
            kwargs["b:a"] = ap.audio_bitrate
        if ap.ar:
            kwargs["ar"] = ap.ar
        if ap.channel_layout:
            kwargs["channel_layout"] = ap.channel_layout

    return kwargs


def normalize_profile_level(
    *, vcodec: str, profile: str | None, level: str | None
) -> tuple[str | None, str | None]:
    "if target vcodec cant use current profile and level we take default"
    if vcodec not in allowed_profiles_levels:
        return profile, level

    allowed = allowed_profiles_levels[vcodec]

    if profile not in allowed["profiles"]:
        profile = default_profiles_levels[vcodec]["profile"]

    if level not in allowed["levels"]:
        level = default_profiles_levels[vcodec]["level"]

    return profile, level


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
    output = os.path.join(
        workdir, f"{uuid.uuid4().hex}.tmp.{target_vp.video_params.video_format}"
    )
    passlog = os.path.join(workdir, f"x264_pass_{uuid.uuid4().hex}")

    filters, output_kwargs = get_video_kwargs(video_params=target_vp)

    target_duration = float(current_vp.video_params.video_duration)

    if "b:v" not in output_kwargs:
        return transcode_once(
            tmp_in=tmp_in, workdir=workdir, current_vp=current_vp, target_vp=target_vp
        )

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
            {
                "pass": 1,
                "passlogfile": passlog,
                "an": None,
            }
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
        output_kwargs.update(audio_kwargs)

        output_kwargs.update(
            {
                "pass": 2,
                "passlogfile": passlog,
            }
        )

        stmt_2 = ffmpeg.output(v, a, output, **output_kwargs).overwrite_output()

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


def get_video_params(*, video_path: str) -> VideoParamsDTO:
    try:
        video_info = ffmpeg.probe(filename=video_path)
    except ffmpeg.Error as e:
        raise ValueError(f"Could not probe video: {e}") from e

    video_stream = None
    audio_stream = None

    for stream in video_info.get("streams", []):
        if stream.get("codec_type") == "video":
            video_stream = stream
        elif stream.get("codec_type") == "audio":
            audio_stream = stream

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

    audio_params = None
    if audio_stream:
        audio_data = {
            "audio_duration": float(audio_stream.get("duration", 0)),
            "audio_bitrate": audio_stream.get("bit_rate"),
            "acodec": audio_stream.get("codec_name"),
            "ar": audio_stream.get("sample_rate"),
            "channel_layout": audio_stream.get("channel_layout"),
        }
        audio_params = AudioParams(**audio_data)

    video_params = VideoParams(**video_data)
    return VideoParamsDTO(video_params=video_params, audio_params=audio_params)


def subtitling_video(
    *, subtitle_path: str, srt_bytes: bytes, input_filepath: str, out_path: str
) -> str:
    try:
        with open(subtitle_path, "wb") as srt:
            srt.write(srt_bytes)

        in_vid = ffmpeg.input(input_filepath)
        in_sub = ffmpeg.input(subtitle_path, f="srt")

        (
            ffmpeg.output(
                in_vid, in_sub, out_path, vcodec="copy", acodec="copy", scodec="mov_text"
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
        return out_path
    except ffmpeg.Error as e:
        if os.path.exists(out_path):
            os.remove(out_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
    finally:
        if os.path.exists(subtitle_path):
            os.remove(subtitle_path)


def convertating_video(*, input_filepath: str, output_path: str, to_fmt: str) -> str:
    stmt = (
        ffmpeg.input(input_filepath)
        .output(output_path, format=to_fmt)
        .overwrite_output()
    )
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg convertation failed: {msg}") from e


def cutting_video(
    *,
    input_filepath: str,
    output_path: str,
    video_params: VideoParamsDTO,
    start_time: timedelta,
    end_time: timedelta,
) -> str:
    start = start_time.total_seconds()
    duration = end_time.total_seconds() - start

    assert isinstance(video_params.audio_params, AudioParams)
    assert isinstance(video_params.audio_params.acodec, str)
    stmt = (
        ffmpeg.input(input_filepath, ss=start)
        .output(
            output_path,
            t=duration,
            vcodec=video_params.video_params.vcodec,
            acodec=video_params.audio_params.acodec,
        )
        .overwrite_output()
    )
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg cut failed: {msg}") from e


def compressing_video(
    *,
    input_filepath: str,
    output_path: str,
    compress_level: CompressLevel,
    video_params: VideoParamsDTO,
) -> str:
    """
    CRF (Constant Rate Factor) - the highter value, the highter compress (0-51)
    Preset - Controlling speed of compress - the slower preset, the better compress
    """
    compress_dict = {
        CompressLevel.LIGHT: {
            "preset": "fast",
            "crf": 18,
        },
        CompressLevel.MODERATE: {
            "preset": "medium",
            "crf": 22,
        },
        CompressLevel.MEDIUM: {
            "preset": "slow",
            "crf": 26,
        },
        CompressLevel.STRONG: {
            "preset": "slower",
            "crf": 28,
        },
        CompressLevel.ULTRA: {
            "preset": "veryslow",
            "crf": 32,
        },
    }
    cp = compress_dict[compress_level]

    audio_bitrate = {
        CompressLevel.LIGHT: "192k",
        CompressLevel.MODERATE: "128k",
        CompressLevel.MEDIUM: "96k",
        CompressLevel.STRONG: "64k",
        CompressLevel.ULTRA: "48k",
    }[compress_level]

    output_kwargs = {
        "crf": cp["crf"],
        "preset": cp["preset"],
        "b:a": audio_bitrate,
        "acodec": "aac",
    }

    if video_params.audio_params is not None and isinstance(
        video_params.audio_params.acodec, str
    ):
        output_kwargs["acodec"] = video_params.audio_params.acodec

    stmt = (
        ffmpeg.input(input_filepath)
        .output(output_path, vcodec="libx264", **output_kwargs)
        .overwrite_output()
    )

    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg compress failed: {msg}") from e


def impose_silence_audio(
    *, input_filepath: str, workdir: str, video_params: VideoParamsDTO
) -> str:
    # Use the smalliest params for silent audio
    default_bitrate = "96000"
    default_ar = "22050"

    ap = video_params.audio_params
    if ap is None:
        audio_bitrate = default_bitrate
        ar = default_ar
    else:
        audio_bitrate = ap.audio_bitrate or default_bitrate
        ar = ap.ar or default_ar

    audio_params = {
        "b:a": audio_bitrate,
        "ar": ar,
    }

    out_filename = f"{uuid.uuid4().hex}.{video_params.video_params.video_format}"
    output_path = os.path.join(workdir, out_filename)

    fltr = "lavfi"  # Use lavfi to generate silence via ffmpeg anullsrc filter
    vd = video_params.video_params.video_duration

    silent = ffmpeg.input(
        f"anullsrc=channel_layout=stereo:sample_rate={audio_params['ar']}",
        format=fltr,
        t=vd,
    )

    cmd = ffmpeg.output(
        ffmpeg.input(input_filepath),
        silent,
        output_path,
        vcodec="copy",
        acodec="aac",  # standart audio codec for all audio and for silent also
        **audio_params,
    )
    try:
        cmd.run(capture_stdout=True, capture_stderr=True)

    except Exception as err:
        if os.path.exists(output_path):
            os.remove(output_path)
        raise RuntimeError(
            f"ffmpeg failed: {
                err.stderr.decode() if hasattr(err, 'stderr') else str(err)
            }"
        ) from err
    return output_path


def join_video_demuxer(*, demuxer_list: str, output: str) -> str:
    try:
        (
            ffmpeg.input(demuxer_list, format="concat", safe="0")
            .output(
                output,
                c="copy",
                **{"avoid_negative_ts": "make_zero"},
                **{"fflags": "+genpts"},
            )
            .run(capture_stdout=True, capture_stderr=True)
        )
    except Exception as err:
        stderr = getattr(err, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(err)
        raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from err

    return output
