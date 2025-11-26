import os
from datetime import timedelta
from typing import Any

import ffmpeg
import magic
from worker.src.domain.dto.video import VideoParamsDTO
from worker.src.domain.enum.enum import CompressLevel, VideoFormat


def get_video_type(*, video_bytes: bytes) -> tuple[str, str]:
    if video_bytes is None:
        raise ValueError("Video is absent")
    mime = magic.from_buffer(buffer=video_bytes, mime=True)
    main, _, video_format = mime.partition("/")

    if main != "video":
        raise ValueError("Not a video file")

    if video_format not in VideoFormat.__members__.values():
        raise ValueError("Format is not allowed")

    return main, video_format


def transcode(*, src: str, destination: str, target: int) -> None:
    # Use to make video to the same params to join videos to one
    p = ffmpeg.probe(src)
    has_audio = any(s["codec_type"] == "audio" for s in p["streams"])
    video_filter = f"scale={target}:-2"
    if has_audio:
        ffmpeg.input(src).output(
            destination,
            vcodec="libx264",
            acodec="aac",
            vf=video_filter,
            preset="medium",
            crf=23,
        ).overwrite_output().run(capture_stdout=True, capture_stderr=True)
    else:
        # if the video doesn't have audio, create silence audio
        duration = float(p["format"]["duration"])
        video = ffmpeg.input(src).video.filter("scale", target, -2)
        audio = (
            ffmpeg.input("anullsrc=channel_layout=stereo:sample_rate=44100", f="lavfi")
            .filter("atrim", end=duration)
            .filter("asetpts", "PTS-STARTPTS")
        )
        (
            ffmpeg.output(
                video,
                audio,
                destination,
                vcodec="libx264",
                acodec="aac",
                preset="medium",
                crf=23,
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )


def get_video_params(*, video_path: str) -> VideoParamsDTO:
    video_info: dict[str, Any] = ffmpeg.probe(filename=video_path)

    res = VideoParamsDTO()

    for item in video_info["streams"]:
        codec_type = item.get("codec_type")
        match codec_type:
            case "video":
                res.video_duration = item["duration"]
                res.width = item["width"]
                res.height = item["height"]
                res.video_codec = item["codec_name"]
                res.pixels = item["pix_fmt"]
                res.avg_frame_rate = item["avg_frame_rate"]
                res.nb_frames = item["nb_frames"]
                res.sample_aspect_ratio = item["sample_aspect_ratio"]
                res.display_aspect_ratio = item["display_aspect_ratio"]

                if "bit_rate" in item:
                    res.video_bit_rate = item["bit_rate"]

            case "audio":
                res.audio_duration = item["duration"]
                res.audio_codec = item["codec_name"]
                res.channel_layout = item["channel_layout"]
                if "bit_rate" in item:
                    res.audio_bit_rate = item["bit_rate"]

                if "sample_rate" in item:
                    res.sample_rate = item["sample_rate"]
    return res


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
    try:
        (
            ffmpeg.input(input_filepath)
            .output(output_path, format=to_fmt)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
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
    try:
        """
        "setpts", "PTS-STARTPTS" to reset timecodes so that the trimmed video starts at 0
        """

        (
            ffmpeg.input(input_filepath)
            .filter_(
                "trim", start=start_time.total_seconds(), end=end_time.total_seconds()
            )
            .filter_("setpts", "PTS-STARTPTS")
            .output(
                output_path,
                vcodec=video_params.video_codec,
                acodec=video_params.audio_codec,
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg cut failed: {msg}") from e


def compressing_video(
    *, input_filepath: str, output_path: str, compress_level: CompressLevel
) -> str:
    compress_dict = {
        CompressLevel.LIGHT: {
            "preset": "fast",
            "bitrate": "4000k",
            "crf": 18,
        },
        CompressLevel.MODERATE: {
            "preset": "medium",
            "bitrate": "2500k",
            "crf": 22,
        },
        CompressLevel.MEDIUM: {
            "preset": "slow",
            "bitrate": "1800k",
            "crf": 26,
        },
        CompressLevel.STRONG: {
            "preset": "slower",
            "bitrate": "1200k",
            "crf": 30,
        },
        CompressLevel.ULTRA: {
            "preset": "veryslow",
            "bitrate": "800k",
            "crf": 36,
        },
    }
    cp = compress_dict[compress_level]

    try:
        (
            ffmpeg.input(input_filepath)
            .output(
                output_path,
                vcodec="libx264",
                acodec="aac",
                crf=cp["crf"],
                preset=cp["preset"],
                **({"b:v": cp["bitrate"]}),
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg compress failed: {msg}") from e


def impose_silence_audio(*, input_filepath: str) -> str:
    return ""
