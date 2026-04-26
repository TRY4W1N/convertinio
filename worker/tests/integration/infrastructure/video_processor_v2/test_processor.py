import uuid
from pathlib import Path

import ffmpeg
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
)
from common.domain.enums import CompressLevel, VideoFormat

from tests.integration.infrastructure.video_processor_v2.const import (
    ASSETS_DIR,
)
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import get_video_info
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


def test_process_join_all_video_with_audio_ok(
    tmp_path: Path, video_processor: VideoProcessorFFmpegV2
) -> None:
    # Arrange
    main_video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"
    join_video_path = ASSETS_DIR / "video" / "video_1.MP4"

    main_info = get_video_info(str(main_video_path))
    join_info = get_video_info(str(join_video_path))

    main_video_bytes = main_video_path.read_bytes()
    join_video_bytes = join_video_path.read_bytes()
    task_id = uuid.uuid4()

    # Act
    result = video_processor.process_join(
        task_id=task_id,
        main_video_bytes=main_video_bytes,
        join_video_bytes=join_video_bytes,
    )
    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    result_info = get_video_info(str(output_path))
    expected = float(main_info.duration) + float(join_info.duration)  # type: ignore[arg-type]
    assert abs(float(result_info.duration) - expected) < 0.1  # type: ignore[arg-type]
    assert result_info.audio_stream is not None


def test_process_join_all_video_without_audio_ok(
    tmp_path: Path, video_processor: VideoProcessorFFmpegV2
) -> None:
    # Arrange
    main_video_path = ASSETS_DIR / "video" / "video_horizontal_silent.mp4"
    join_video_path = ASSETS_DIR / "video" / "video_vertical_silent.mp4"

    main_info = get_video_info(str(main_video_path))
    join_info = get_video_info(str(join_video_path))

    main_video_bytes = main_video_path.read_bytes()
    join_video_bytes = join_video_path.read_bytes()
    task_id = uuid.uuid4()

    # Act
    result = video_processor.process_join(
        task_id=task_id,
        main_video_bytes=main_video_bytes,
        join_video_bytes=join_video_bytes,
    )
    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    result_info = get_video_info(str(output_path))
    expected = float(main_info.duration) + float(join_info.duration)  # type: ignore[arg-type]
    assert abs(float(result_info.duration) - expected) < 0.1  # type: ignore[arg-type]
    assert result_info.audio_stream is None


def test_process_join_one_video_without_audio_ok(
    tmp_path: Path, video_processor: VideoProcessorFFmpegV2
) -> None:
    # Arrange
    main_video_path = ASSETS_DIR / "video" / "video_horizontal_silent.mp4"
    join_video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"

    main_info = get_video_info(str(main_video_path))
    join_info = get_video_info(str(join_video_path))

    main_video_bytes = main_video_path.read_bytes()
    join_video_bytes = join_video_path.read_bytes()
    task_id = uuid.uuid4()

    # Act
    result = video_processor.process_join(
        task_id=task_id,
        main_video_bytes=main_video_bytes,
        join_video_bytes=join_video_bytes,
    )
    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    result_info = get_video_info(str(output_path))
    expected = float(main_info.duration) + float(join_info.duration)  # type: ignore[arg-type]
    assert abs(float(result_info.duration) - expected) < 0.1  # type: ignore[arg-type]
    assert result_info.audio_stream is not None


def test_process_cutting(
    tmp_path: Path,
    video_processor: VideoProcessorFFmpegV2,
) -> None:
    # Arrange
    video_path = ASSETS_DIR / "video" / "video_vertical_cat.mp4"
    video_bytes = video_path.read_bytes()
    params = TaskVideoCuttingParamsDTO(start_seconds=0.5, end_seconds=2.5)
    task_id = uuid.uuid4()

    # Act
    result = video_processor.process_cutting(
        task_id=task_id,
        video=video_bytes,
        params=params,
    )

    # Assert
    assert isinstance(result.content, bytes)
    assert result.content
    output_path = tmp_path / "output.mp4"
    output_path.write_bytes(result.content)
    result_info = get_video_info(str(output_path))
    assert abs(float(result_info.duration) - 2.0) < 0.5  # type: ignore[arg-type]
