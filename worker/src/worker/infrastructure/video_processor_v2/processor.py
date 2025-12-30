import logging
import os
import shutil
import tempfile
import uuid

import ffmpeg
from structlog import get_logger

from worker.domain.dto.task_v2 import TaskSubtitlingParamsDTO
from worker.domain.enum.task import VideoFormat

logger: logging.Logger = get_logger()


def _get_video_type(input_path: str) -> VideoFormat:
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


def _run_ffmpeg(stmt: ffmpeg.nodes.OutputStream) -> None:
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg failed: {msg}") from e


class VideoProcessorFFmpegV2:
    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> bytes:
        logger.debug(
            "Starting subtitle burn-in",
            extra={"task_id": str(task_id), "font_size": params.font_size},
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug("Temporary directory created", extra={"tmpdir": tmpdir})

        input_path = os.path.join(tmpdir, "input")
        subtitle_path = os.path.join(tmpdir, "subtitles.srt")
        logger.debug("Input/output paths prepared")

        try:
            logger.debug("Writing input video file")
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            logger.debug("Writing subtitles file")
            with open(subtitle_path, "wb") as subtitle_file:
                subtitle_file.write(srt)

            video_format = _get_video_type(input_path=input_path)
            logger.debug(
                "Detected video format",
                extra={"video_format": video_format.value},
            )

            output_path = os.path.join(tmpdir, f"output.{video_format.value}")

            logger.info(
                "Running ffmpeg to burn subtitles",
                extra={"input_path": input_path, "subtitle_path": subtitle_path},
            )
            stream = ffmpeg.input(input_path)
            stream = stream.filter(
                "subtitles",
                subtitle_path,
                force_style=f"Fontsize={params.font_size}",
            )
            stmt = ffmpeg.output(
                stream,
                output_path,
                vcodec="libx264",
                acodec="copy",
            ).overwrite_output()
            _run_ffmpeg(stmt)

            logger.debug("Reading processed output", extra={"output_path": output_path})
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error("Subtitling failed", extra={"tmpdir": tmpdir})
            raise

        logger.debug("Cleaning up temporary directory", extra={"tmpdir": tmpdir})
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug("Subtitle burn-in completed")
        return content
