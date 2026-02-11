import os
import uuid

import ffmpeg
from logs import get_logger

from worker.infrastructure.video_processor_v2.dto.video import VideoInfo
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import run_ffmpeg

logger = get_logger()


def impose_silence_audio_with_ffmpeg(
    *,
    input_filepath: str,
    workdir: str,
    output_path: str,
    video_params: VideoInfo,
) -> str:
    logger.info("Impose silent audio", input_path=input_filepath)

    assert video_params.duration
    video_duration = float(video_params.duration)
    silent_audio_file = os.path.join(workdir, f"silent_{uuid.uuid4().hex}.aac")

    stmt = (
        ffmpeg.input(f"aevalsrc=0|0:d={video_duration}", f="lavfi")
        .output(silent_audio_file, acodec="aac", ar="22050", ac=2, f="adts")
        .overwrite_output()
    )

    try:
        run_ffmpeg(stmt=stmt)
    except Exception as e:
        stderr = getattr(e, "stderr", b"")
        logger.error("ffmpeg failed: %s", stderr.decode(errors="ignore"))
        if os.path.exists(silent_audio_file):
            os.remove(silent_audio_file)
        raise RuntimeError(f"Failed to create silent audio file: {e}") from e

    stmt = ffmpeg.output(
        ffmpeg.input(input_filepath).video,
        ffmpeg.input(silent_audio_file).audio,
        output_path,
        vcodec="copy",
        acodec="copy",
        shortest=None,
    ).overwrite_output()

    try:
        run_ffmpeg(stmt=stmt)
        if os.path.exists(silent_audio_file):
            os.remove(silent_audio_file)

    except Exception as e:
        stderr = getattr(e, "stderr", b"")
        logger.error("ffmpeg failed: %s", stderr.decode(errors="ignore"))
        stmt = ffmpeg.input(input_filepath)

        stmt = stmt.output(
            output_path,
            vcodec="copy",
            af="anullsrc=r=22050:cl=stereo",
            acodec="aac",
            t=video_duration,
        ).overwrite_output()

        try:
            run_ffmpeg(stmt=stmt)
        except Exception as e2:
            stderr = getattr(e, "stderr", b"")
            logger.error("ffmpeg failed: %s", stderr.decode(errors="ignore"))
            raise RuntimeError(f"All methods failed to add silent audio: {e2}") from e2
    return output_path
