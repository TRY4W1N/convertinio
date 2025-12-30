import datetime
from collections.abc import Callable
from pathlib import Path

import ffmpeg
import magic
from common.domain import enums

from tests.integration.infrastructure.video_processor_v1.dto import (
    VideoParametersTestDTO,
)
from tests.integration.infrastructure.video_processor_v1.utils import (
    read_file,
    write_file,
)
from worker.domain.dto.task_v1 import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskJoiningParamsDTO,
    TaskSubtitlesParamsDTO,
    VideoRefDTO,
)
from worker.domain.enum.task import CompressLevel, VideoFormat
from worker.infrastructure.video_processor_v1.const import mime_to_ext
from worker.infrastructure.video_processor_v1.processor import VideoProcessorFFmpegV1


def test_conversion_returns_expected_format(
    create_test_video: Callable[..., str], tmp_dir: str
) -> None:
    # Arrange
    video_path = create_test_video(tmp_dir=tmp_dir)
    format_to = VideoFormat.AVI.value
    task = TaskConvertParamsDTO(from_fmt=VideoFormat.MP4.value, to_fmt=format_to)
    task_type = enums.TaskType.CONVERTATION
    video_bytes = read_file(video_path)

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=video_bytes, task=task, task_type=task_type)

    # Assert
    assert isinstance(res, bytes)
    mime = magic.from_buffer(buffer=res, mime=True)
    main, _, res_video_mime = mime.partition("/")
    assert main == "video"
    res_video_format = mime_to_ext[res_video_mime]
    assert res_video_format == format_to


def test_cut_returns_trimmed_duration(
    create_test_video: Callable[..., str], tmp_dir: str
) -> None:
    # Arrange
    video_path = create_test_video(tmp_dir=tmp_dir)
    start_time = datetime.timedelta(seconds=1)
    end_time = datetime.timedelta(seconds=2)
    task = TaskCuttingParamsDTO(start_time=start_time, end_time=end_time)
    task_type = enums.TaskType.VIDEO_CUTTING
    video_bytes = read_file(filepath=video_path)

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=video_bytes, task=task, task_type=task_type)

    # Assert
    assert isinstance(res, bytes)
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    video_info = ffmpeg.probe(input_path)
    duration = float(video_info["format"]["duration"])
    assert duration == end_time.total_seconds() - start_time.total_seconds()


def test_compress_reduces_size(
    create_test_video: Callable[..., str], tmp_dir: str
) -> None:
    # Arrange
    video_path = create_test_video(tmp_dir=tmp_dir)
    task = TaskCompressParamsDTO(compress_level=CompressLevel.MEDIUM)
    task_type = enums.TaskType.COMPRESSION
    video_bytes = read_file(filepath=video_path)
    input_size_mb = len(video_bytes) / (1024 * 1024)

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=video_bytes, task=task, task_type=task_type)

    # Assert
    res_size_mb = len(res) / (1024 * 1024)
    assert input_size_mb >= res_size_mb * 2


def test_subtitles_embeds_stream_and_content(
    create_test_video: Callable[..., str], tmp_dir: str
) -> None:
    # Arrange
    video_path = create_test_video(tmp_dir=tmp_dir)
    hello = "Hello"
    world = "World"
    first_sub = f"Dialogue: 0,0:00:00.00,0:00:01.50,Default,,0,0,0,,{hello}"
    second_sub = f"Dialogue: 0,0:00:01.50,0:00:02.00,Default,,0,0,0,,{world}"
    srt_text = (first_sub + "\n" + second_sub).encode("utf-8")
    task = TaskSubtitlesParamsDTO(
        info_bytes=srt_text,
        font_size=40,
        primary_color="&H000000FF",
    )
    task_type = enums.TaskType.SUBTITLING
    video_bytes = read_file(video_path)

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=video_bytes, task=task, task_type=task_type)

    # Assert
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    res_video_info = ffmpeg.probe(input_path)
    subtitle_streams = [
        s for s in res_video_info["streams"] if s.get("codec_type") == "subtitle"
    ]
    assert len(subtitle_streams) == 1
    out_srt_bytes, _ = (
        ffmpeg.input(input_path)
        .output("pipe:1", format="srt", map="0:s:0")
        .run(capture_stdout=True, capture_stderr=True)
    )
    parsed_srt_text = out_srt_bytes.decode("utf-8", errors="replace")
    blocks = [b.strip() for b in parsed_srt_text.strip().split("\n\n") if b.strip()]
    assert len(blocks) == 2
    assert hello in blocks[0]
    assert world in blocks[1]


def test_join_without_quality_preservation_returns_combined_duration(
    create_test_video_list: Callable[..., list[str]], tmp_dir: str
) -> None:
    # Arrange
    main_video_params = VideoParametersTestDTO(
        video_format=VideoFormat.MP4.value,
        fps=60,
        height=1080,
        width=1920,
        duration=6,
        is_silent=False,
    )
    video_add_params = VideoParametersTestDTO(
        video_format=VideoFormat.MOV.value,
        fps=30,
        height=240,
        width=320,
        duration=3,
        is_silent=False,
    )
    main_video, video_add = create_test_video_list(
        tmp_dir=tmp_dir, video_list_params=[main_video_params, video_add_params]
    )
    v_a_bytes = read_file(main_video)
    v_b_bytes = read_file(video_add)
    vr = VideoRefDTO(video_bytes=v_b_bytes, order=1)
    task = TaskJoiningParamsDTO(videos=[vr], save_quality=False)
    task_type = enums.TaskType.VIDEO_JOINING
    video_a_info = ffmpeg.probe(main_video)
    video_b_info = ffmpeg.probe(video_add)
    duration_a = float(video_a_info["format"]["duration"])
    duration_b = float(video_b_info["format"]["duration"])
    arrange_duration = duration_a + duration_b

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

    # Assert
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    video_info = ffmpeg.probe(input_path)
    res_duration = float(video_info["format"]["duration"])
    assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
    Path(input_path).unlink(missing_ok=True)


def test_join_with_quality_preservation_returns_combined_duration(
    tmp_dir: str,
) -> None:
    # Arrange
    root = Path(__file__).resolve().parents[3]
    main_video_path = root / "assets/video/video_2.MOV"
    video_add_path = root / "assets/video/video_1.MP4"
    v_a_bytes = read_file(str(main_video_path))
    v_b_bytes = read_file(str(video_add_path))
    vr = VideoRefDTO(video_bytes=v_b_bytes, order=1)
    task = TaskJoiningParamsDTO(videos=[vr], save_quality=True)
    task_type = enums.TaskType.VIDEO_JOINING
    video_a_info = ffmpeg.probe(main_video_path)
    video_b_info = ffmpeg.probe(video_add_path)
    duration_a = float(video_a_info["format"]["duration"])
    duration_b = float(video_b_info["format"]["duration"])
    arrange_duration = duration_a + duration_b

    # Act
    processor = VideoProcessorFFmpegV1()
    res = processor.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

    # Assert
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    video_info = ffmpeg.probe(input_path)
    res_duration = float(video_info["format"]["duration"])
    assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
    Path(input_path).unlink(missing_ok=True)
