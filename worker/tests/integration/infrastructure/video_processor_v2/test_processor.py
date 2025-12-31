import uuid
from pathlib import Path

import ffmpeg

from tests.integration.infrastructure.video_processor_v2.const import (
    ASSETS_DIR,
)
from worker.domain.dto.task_v2 import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
)
from worker.domain.enum.task import CompressLevel, VideoFormat
from worker.infrastructure.video_processor_v2.processor import VideoProcessorFFmpegV2


def test_process_subtitling(
    tmp_path: Path,
    video_processor: VideoProcessorFFmpegV2,
) -> None:
    # Arrange
    video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"
    subtitle_path = ASSETS_DIR / "subs" / "max_5s.srt"
    video_bytes = video_path.read_bytes()
    subtitle_bytes = subtitle_path.read_bytes()
    params = TaskSubtitlingParamsDTO(font_size=24)
    task_id = uuid.uuid4()
    input_probe = ffmpeg.probe(str(video_path))
    input_duration = float(input_probe["format"]["duration"])

    # Act
    result = video_processor.process_subtitling(
        task_id=task_id,
        video=video_bytes,
        srt=subtitle_bytes,
        params=params,
    )

    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    output_probe = ffmpeg.probe(str(output_path))
    format_name = output_probe["format"]["format_name"]
    output_duration = float(output_probe["format"]["duration"])
    assert "mp4" in format_name.split(",")
    assert abs(output_duration - input_duration) <= 1.0


def test_process_compression(
    tmp_path: Path,
    video_processor: VideoProcessorFFmpegV2,
) -> None:
    # Arrange
    video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"
    video_bytes = video_path.read_bytes()
    params = TaskCompressionParamsDTO(level=CompressLevel.SHAKAL)
    task_id = uuid.uuid4()
    input_probe = ffmpeg.probe(str(video_path))
    input_duration = float(input_probe["format"]["duration"])

    # Act
    result = video_processor.process_compression(
        task_id=task_id,
        video=video_bytes,
        params=params,
    )

    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    output_probe = ffmpeg.probe(str(output_path))
    format_name = output_probe["format"]["format_name"]
    output_duration = float(output_probe["format"]["duration"])
    assert "mp4" in format_name.split(",")
    assert abs(output_duration - input_duration) <= 1.0


def test_process_convertation(
    tmp_path: Path,
    video_processor: VideoProcessorFFmpegV2,
) -> None:
    # Arrange
    video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"
    video_bytes = video_path.read_bytes()
    params = TaskConvertationParamsDTO(to_format=VideoFormat.MKV)
    task_id = uuid.uuid4()
    input_probe = ffmpeg.probe(str(video_path))
    input_duration = float(input_probe["format"]["duration"])

    # Act
    result = video_processor.process_convertation(
        task_id=task_id,
        video=video_bytes,
        params=params,
    )

    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mkv"
    output_path.write_bytes(result.content)
    output_probe = ffmpeg.probe(str(output_path))
    format_name = output_probe["format"]["format_name"]
    output_duration = float(output_probe["format"]["duration"])
    assert "matroska" in format_name.split(",")
    assert abs(output_duration - input_duration) <= 1.0
