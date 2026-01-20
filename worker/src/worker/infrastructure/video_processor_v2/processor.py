import os
import shutil
import tempfile
import uuid

import ffmpeg
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
)
from common.domain.enums import CompressLevel, VideoFormat
from logs import get_logger

from worker.application.ports.processor import VideoProcessor
from worker.domain.dto.task_v2 import VideoProcessingResultDTO
from worker.infrastructure.video_processor_v2.dto.video import (
    AudioStreamInfo,
    VideoInfo,
    VideoStreamInfo,
)

logger = get_logger()


_COMPRESS_PRESETS: dict[CompressLevel, dict[str, int | str]] = {
    CompressLevel.LIGHT: {"preset": "fast", "crf": 18, "audio_bitrate": "192k"},
    CompressLevel.MODERATE: {"preset": "medium", "crf": 22, "audio_bitrate": "128k"},
    CompressLevel.MEDIUM: {"preset": "slow", "crf": 26, "audio_bitrate": "96k"},
    CompressLevel.STRONG: {"preset": "slower", "crf": 28, "audio_bitrate": "64k"},
    CompressLevel.ULTRA: {"preset": "veryslow", "crf": 32, "audio_bitrate": "48k"},
    CompressLevel.SHAKAL: {"preset": "ultrafast", "crf": 44, "audio_bitrate": "16k"},
}


def _get_video_info(input_path: str) -> VideoInfo:
    def _safe_int(x: str | None = None) -> int | None:
        try:
            if x is None:
                return None
            return int(x)
        except Exception:
            return None

    try:
        info = ffmpeg.probe(input_path)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode("utf-8", errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffprobe failed for {input_path}:\n{msg}") from e

    video_info = VideoInfo()

    fmt = info.get("format", {}) or {}
    video_info.duration = fmt.get("duration")
    video_info.video_format = _get_video_type(input_path=input_path)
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
                video_info.duration = s.get("duration")
            video_stream = VideoStreamInfo()
            video_stream.width = _safe_int(s.get("width"))
            video_stream.height = _safe_int(s.get("height"))
            video_stream.pix_fmt = s.get("pix_fmt")
            video_stream.sample_aspect_ratio = s.get("sample_aspect_ratio")
            video_stream.display_aspect_ratio = s.get("display_aspect_ratio")

            video_info.video_stream = video_stream

        elif codec_type == "audio" and audio_stream is None:
            audio_stream = AudioStreamInfo()
            audio_stream.sample_rate = _safe_int(s.get("sample_rate"))
            audio_stream.channels = _safe_int(s.get("channels"))
            audio_stream.channel_layout = s.get("channel_layout")
            audio_stream.sample_fmt = s.get("sample_fmt")
            audio_stream.bit_rate = s.get("bit_rate")
            video_info.audio_stream = audio_stream
    return video_info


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
    def __init__(self, *, video_processor: VideoProcessor) -> None:
        self._video_processor = video_processor

    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> VideoProcessingResultDTO:
        logger.debug(
            "Starting subtitle burn-in",
            task_id=str(task_id),
            font_size=params.font_size,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug("Temporary directory created", tmpdir=tmpdir)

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
                video_format=video_format.value,
            )

            output_path = os.path.join(tmpdir, f"output.{video_format.value}")

            logger.info(
                "Running ffmpeg to burn subtitles",
                input_path=input_path,
                subtitle_path=subtitle_path,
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

            logger.debug("Reading processed output", output_path=output_path)
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error("Subtitling failed", tmpdir=tmpdir)
            raise

        logger.debug("Cleaning up temporary directory", tmpdir=tmpdir)
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug("Subtitle burn-in completed")
        return VideoProcessingResultDTO(content=content, fmt=video_format)

    def process_compression(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskCompressionParamsDTO,
    ) -> VideoProcessingResultDTO:
        logger.debug(
            "Starting video compression",
            task_id=str(task_id),
            level=params.level.value,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug("Temporary directory created", tmpdir=tmpdir)

        input_path = os.path.join(tmpdir, "input")
        logger.debug("Input/output paths prepared")

        try:
            logger.debug("Writing input video file")
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            video_format = _get_video_type(input_path=input_path)
            logger.debug(
                "Detected video format",
                video_format=video_format.value,
            )

            output_path = os.path.join(tmpdir, f"output.{video_format.value}")
            preset = _COMPRESS_PRESETS[params.level]
            logger.info(
                "Running ffmpeg to compress video",
                input_path=input_path,
                level=params.level.value,
            )
            stmt = (
                ffmpeg.input(input_path)
                .output(
                    output_path,
                    vcodec="libx264",
                    crf=preset["crf"],
                    preset=preset["preset"],
                    **{"b:a": preset["audio_bitrate"], "acodec": "aac"},
                )
                .overwrite_output()
            )
            _run_ffmpeg(stmt)

            logger.debug("Reading processed output", output_path=output_path)
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error("Compression failed", tmpdir=tmpdir)
            raise

        logger.debug("Cleaning up temporary directory", tmpdir=tmpdir)
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug("Video compression completed")
        return VideoProcessingResultDTO(content=content, fmt=video_format)

    def process_convertation(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskConvertationParamsDTO,
    ) -> VideoProcessingResultDTO:
        logger.debug(
            "Starting video convertation",
            task_id=str(task_id),
            to_format=params.to_format.value,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug("Temporary directory created", tmpdir=tmpdir)

        input_path = os.path.join(tmpdir, "input")
        logger.debug("Input/output paths prepared")

        try:
            logger.debug("Writing input video file")
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            output_path = os.path.join(tmpdir, f"output.{params.to_format.value}")
            logger.info(
                "Running ffmpeg to convert video",
                input_path=input_path,
                to_format=params.to_format.value,
            )
            stmt = ffmpeg.input(input_path).output(output_path).overwrite_output()
            _run_ffmpeg(stmt)

            logger.debug("Reading processed output", output_path=output_path)
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error("Convertation failed", tmpdir=tmpdir)
            raise

        logger.debug("Cleaning up temporary directory", tmpdir=tmpdir)
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug("Video convertation completed")
        return VideoProcessingResultDTO(content=content, fmt=params.to_format)

    def process_join(
        self,
        task_id: uuid.UUID,
        main_video_bytes: bytes,
        join_video_bytes: bytes,
    ) -> VideoProcessingResultDTO:
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug("Temporary directory created", tmpdir=tmpdir)

        main_video_path = os.path.join(tmpdir, "main_input")
        join_video_path = os.path.join(tmpdir, "join_input")
        logger.debug("Input/output paths prepared")

        try:
            with open(main_video_path, "wb") as main_file:
                main_file.write(main_video_bytes)

            with open(join_video_path, "wb") as join_file:
                join_file.write(join_video_bytes)

            main_video_path, join_video_path = (
                self._video_processor.prepare_videos_for_concat(
                    main_video_path=main_video_path,
                    join_video_path=join_video_path,
                    tmpdir=tmpdir,
                )
            )

            main_file_info = _get_video_info(input_path=main_video_path)
            join_file_info = _get_video_info(input_path=join_video_path)

            output_format = _get_video_type(input_path=main_video_path)
            output_path = os.path.join(tmpdir, f"output.{output_format.value.lower()}")

            result = self._video_processor.concat(
                main_file_path=main_video_path,
                main_file_info=main_file_info,
                join_video_path=join_video_path,
                join_video_info=join_file_info,
                output=output_path,
            )

            with open(result, "rb") as b:
                data = b.read()

            res = VideoProcessingResultDTO(content=data, fmt=output_format)
            return res
        except Exception as err:
            raise ValueError(f"Join video execute error {err=}") from err
