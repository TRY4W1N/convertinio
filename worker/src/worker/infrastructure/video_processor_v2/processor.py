import os
import shutil
import tempfile
import uuid

import ffmpeg
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
)
from common.domain.enums import CompressLevel, TaskType
from logs import get_logger

from worker.domain.dto.task_v2 import VideoProcessingResultDTO
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import (
    get_video_info,
    get_video_type,
    run_ffmpeg,
)
from worker.infrastructure.video_processor_v2.ports.processor import (
    JoinOperationProcessor,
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


class VideoProcessorFFmpegV2:
    def __init__(self, *, join_processor: JoinOperationProcessor) -> None:
        self._join_processor = join_processor

    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> VideoProcessingResultDTO:
        task_type = TaskType.SUBTITLING
        logger.debug(
            "Starting video processing",
            task_id=str(task_id),
            task_type=task_type.name,
            font_size=params.font_size,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug(
            "Temporary directory created",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )

        input_path = os.path.join(tmpdir, "input")
        subtitle_path = os.path.join(tmpdir, "subtitles.srt")
        logger.debug(
            "Input/output paths prepared",
            task_id=str(task_id),
            task_type=task_type.name,
        )

        try:
            logger.debug(
                "Writing input video file",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            logger.debug(
                "Writing subtitles file",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            with open(subtitle_path, "wb") as subtitle_file:
                subtitle_file.write(srt)

            video_format = get_video_type(input_path=input_path)
            logger.debug(
                "Detected video format",
                task_id=str(task_id),
                task_type=task_type.name,
                video_format=video_format.value,
            )

            output_path = os.path.join(tmpdir, f"output.{video_format.value}")

            logger.info(
                "Running ffmpeg for video processing",
                task_id=str(task_id),
                task_type=task_type.name,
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
            run_ffmpeg(stmt, task_id=task_id, task_type=task_type.name)

            logger.debug(
                "Reading processed output",
                task_id=str(task_id),
                task_type=task_type.name,
                output_path=output_path,
            )
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error(
                "Video processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
                tmpdir=tmpdir,
            )
            raise

        logger.debug(
            "Cleaning up temporary directory",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug(
            "Video processing completed",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        return VideoProcessingResultDTO(content=content, fmt=video_format)

    def process_compression(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskCompressionParamsDTO,
    ) -> VideoProcessingResultDTO:
        task_type = TaskType.COMPRESSION
        logger.debug(
            "Starting video processing",
            task_id=str(task_id),
            task_type=task_type.name,
            level=params.level.value,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug(
            "Temporary directory created",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )

        input_path = os.path.join(tmpdir, "input")
        logger.debug(
            "Input/output paths prepared",
            task_id=str(task_id),
            task_type=task_type.name,
        )

        try:
            logger.debug(
                "Writing input video file",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            video_format = get_video_type(input_path=input_path)
            logger.debug(
                "Detected video format",
                task_id=str(task_id),
                task_type=task_type.name,
                video_format=video_format.value,
            )

            output_path = os.path.join(tmpdir, f"output.{video_format.value}")
            preset = _COMPRESS_PRESETS[params.level]
            logger.info(
                "Running ffmpeg for video processing",
                task_id=str(task_id),
                task_type=task_type.name,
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
            run_ffmpeg(stmt, task_id=task_id, task_type=task_type.name)

            logger.debug(
                "Reading processed output",
                task_id=str(task_id),
                task_type=task_type.name,
                output_path=output_path,
            )
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error(
                "Video processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
                tmpdir=tmpdir,
            )
            raise

        logger.debug(
            "Cleaning up temporary directory",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug(
            "Video processing completed",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        return VideoProcessingResultDTO(content=content, fmt=video_format)

    def process_convertation(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskConvertationParamsDTO,
    ) -> VideoProcessingResultDTO:
        task_type = TaskType.CONVERTATION
        logger.debug(
            "Starting video processing",
            task_id=str(task_id),
            task_type=task_type.name,
            to_format=params.to_format.value,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug(
            "Temporary directory created",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )

        input_path = os.path.join(tmpdir, "input")
        logger.debug(
            "Input/output paths prepared",
            task_id=str(task_id),
            task_type=task_type.name,
        )

        try:
            logger.debug(
                "Writing input video file",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            output_path = os.path.join(tmpdir, f"output.{params.to_format.value}")
            logger.info(
                "Running ffmpeg for video processing",
                task_id=str(task_id),
                task_type=task_type.name,
                input_path=input_path,
                to_format=params.to_format.value,
            )
            stmt = ffmpeg.input(input_path).output(output_path).overwrite_output()
            run_ffmpeg(stmt, task_id=task_id, task_type=task_type.name)

            logger.debug(
                "Reading processed output",
                task_id=str(task_id),
                task_type=task_type.name,
                output_path=output_path,
            )
            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception:
            logger.error(
                "Video processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
                tmpdir=tmpdir,
            )
            raise

        logger.debug(
            "Cleaning up temporary directory",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )
        try:
            shutil.rmtree(tmpdir)
        except OSError as e:
            raise OSError("Deleting directory error") from e

        logger.debug(
            "Video processing completed",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        return VideoProcessingResultDTO(content=content, fmt=params.to_format)

    def process_join(
        self,
        task_id: uuid.UUID,
        main_video_bytes: bytes,
        join_video_bytes: bytes,
    ) -> VideoProcessingResultDTO:
        task_type = TaskType.VIDEO_JOINING
        logger.debug(
            "Starting video processing",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug(
            "Temporary directory created",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )

        main_video_path = os.path.join(tmpdir, "main_input")
        join_video_path = os.path.join(tmpdir, "join_input")
        logger.debug(
            "Input/output paths prepared",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        processing_error: Exception | None = None

        try:
            with open(main_video_path, "wb") as main_file:
                main_file.write(main_video_bytes)

            with open(join_video_path, "wb") as join_file:
                join_file.write(join_video_bytes)

            main_video_path, join_video_path = (
                self._join_processor.prepare_videos_for_concat(
                    main_video_path=main_video_path,
                    join_video_path=join_video_path,
                    tmpdir=tmpdir,
                )
            )

            main_file_info = get_video_info(input_path=main_video_path)
            join_file_info = get_video_info(input_path=join_video_path)

            output_format = get_video_type(input_path=main_video_path)
            output_path = os.path.join(tmpdir, f"output.{output_format.value.lower()}")

            result = self._join_processor.concat(
                main_file_path=main_video_path,
                main_file_info=main_file_info,
                join_video_path=join_video_path,
                join_video_info=join_file_info,
                output=output_path,
            )

            with open(result, "rb") as b:
                data = b.read()

        except Exception as err:
            processing_error = err
            raise ValueError(f"Join video execute error {err=}") from err
        finally:
            logger.debug(
                "Cleaning up temporary directory",
                task_id=str(task_id),
                task_type=task_type.name,
                tmpdir=tmpdir,
            )
            try:
                shutil.rmtree(tmpdir)
            except OSError as e:
                logger.exception(
                    "Failed to cleanup temporary directory after join",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    tmpdir=tmpdir,
                )
                if processing_error is None:
                    raise OSError("Deleting directory error") from e

        res = VideoProcessingResultDTO(content=data, fmt=output_format)
        return res

    def process_cutting(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskVideoCuttingParamsDTO,
    ) -> VideoProcessingResultDTO:
        task_type = TaskType.VIDEO_CUTTING
        logger.debug(
            "Starting video processing",
            task_id=str(task_id),
            task_type=task_type.name,
            start_seconds=params.start_seconds,
            end_seconds=params.end_seconds,
        )
        tmpdir = tempfile.mkdtemp(prefix=f"{task_id}-")
        logger.debug(
            "Temporary directory created",
            task_id=str(task_id),
            task_type=task_type.name,
            tmpdir=tmpdir,
        )

        input_path = os.path.join(tmpdir, "input")
        processing_error: Exception | None = None

        try:
            with open(input_path, "wb") as video_file:
                video_file.write(video)

            input_info = get_video_info(input_path=input_path)
            output_format = get_video_type(input_path=input_path)
            output_path = os.path.join(tmpdir, f"output.{output_format.value}")
            duration = round(params.end_seconds - params.start_seconds, 1)
            video_codec = (
                input_info.video_stream.codec
                if input_info.video_stream is not None
                and input_info.video_stream.codec is not None
                else "libx264"
            )
            stream = ffmpeg.input(input_path, ss=params.start_seconds)
            if input_info.audio_stream is None:
                stmt = ffmpeg.output(
                    stream.video,
                    output_path,
                    t=duration,
                    vcodec=video_codec,
                ).overwrite_output()
            else:
                audio_codec = input_info.audio_stream.codec or "aac"
                stmt = ffmpeg.output(
                    stream.video,
                    stream.audio,
                    output_path,
                    t=duration,
                    vcodec=video_codec,
                    acodec=audio_codec,
                ).overwrite_output()
            run_ffmpeg(stmt, task_id=task_id, task_type=task_type.name)

            with open(output_path, "rb") as out_file:
                content = out_file.read()
        except Exception as err:
            processing_error = err
            raise
        finally:
            logger.debug(
                "Cleaning up temporary directory",
                task_id=str(task_id),
                task_type=task_type.name,
                tmpdir=tmpdir,
            )
            try:
                shutil.rmtree(tmpdir)
            except OSError as e:
                logger.exception(
                    "Failed to cleanup temporary directory after cutting",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    tmpdir=tmpdir,
                )
                if processing_error is None:
                    raise OSError("Deleting directory error") from e

        return VideoProcessingResultDTO(content=content, fmt=output_format)
