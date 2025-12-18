import os

import ffmpeg

from worker.src.worker.domain.dto.video import VideoParamsDTO
from worker.src.worker.domain.enum.task import CompressLevel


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
