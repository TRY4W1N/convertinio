import ffmpeg

from worker.domain.enum.task import CompressLevel
from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams

COMPRESS_DICT = {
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
    CompressLevel.SHAKAL: {
        "preset": "ultrafast",
        "crf": 44,
    },
}


AUDIO_BITRATE = {
    CompressLevel.LIGHT: "192k",
    CompressLevel.MODERATE: "128k",
    CompressLevel.MEDIUM: "96k",
    CompressLevel.STRONG: "64k",
    CompressLevel.ULTRA: "48k",
    CompressLevel.SHAKAL: "16k",
}


def compressing_video(
    *,
    input_filepath: str,
    output_path: str,
    compress_level: CompressLevel,
    video_params: VideoParams,
    audio_params: AudioParams | None,
) -> str:
    """
    CRF (Constant Rate Factor) - the higher value, the higher compress (0-51)
    Preset - Controlling speed of compress - the slower preset, the better compress
    """

    cp = COMPRESS_DICT[compress_level]
    audio_bitrate = AUDIO_BITRATE[compress_level]

    output_kwargs = {
        "crf": cp["crf"],
        "preset": cp["preset"],
        "b:a": audio_bitrate,
        "acodec": "aac",
    }

    if audio_params is not None and isinstance(audio_params.acodec, str):
        output_kwargs["acodec"] = audio_params.acodec

    stmt = (
        ffmpeg.input(input_filepath)
        .output(output_path, vcodec="libx264", **output_kwargs)
        .overwrite_output()
    )

    try:
        stmt.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg compress failed: {msg}") from e
    return output_path
