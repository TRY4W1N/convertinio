import datetime
import os
from collections.abc import Iterator
from pathlib import Path

import ffmpeg
import magic
import pytest

from worker.src.domain.dto.task import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskDTO,
    TaskJoiningParamsDTO,
    TaskSubtitlesParamsDTO,
    VideoRefDTO,
)
from worker.src.domain.enum.enum import CompressLevel, TaskType, VideoFormat
from worker.src.usecase.worker import VideoEditingUsecase
from worker.tests.const import mime_to_ext
from worker.tests.worker.utils import bytes_to_file


# pytest tests/worker/test_worker.py::test_convertation_ok -v -s
def test_convertation_ok(test_video: Iterator[Path]) -> None:
    # Arrange
    format_to = VideoFormat.AVI
    t = TaskDTO(task=TaskConvertParamsDTO(from_fmt=VideoFormat.MP4, to_fmt=format_to))
    task_type = TaskType.CONVERTATION
    # Act
    uc = VideoEditingUsecase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t, task_type=task_type)

    assert isinstance(res, bytes)

    mime = magic.from_buffer(buffer=res, mime=True)
    main, _, res_video_mime = mime.partition("/")

    assert main == "video"

    res_video_format = mime_to_ext[res_video_mime]
    assert res_video_format == format_to


# pytest tests/worker/test_worker.py::test_cut_ok -v -s
def test_cut_ok(test_video: Iterator[Path]) -> None:
    # Arrange
    start_time = datetime.timedelta(seconds=1)
    end_time = datetime.timedelta(seconds=2)
    t = TaskDTO(task=TaskCuttingParamsDTO(start_time=start_time, end_time=end_time))
    task_type = TaskType.VIDEO_CUTTING

    input_path = bytes_to_file(test_video.read_bytes())
    video_info = ffmpeg.probe(input_path)
    print(f"{video_info=}")

    # Act
    uc = VideoEditingUsecase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t, task_type=task_type)

    assert isinstance(res, bytes)

    input_path = bytes_to_file(res)

    # video_info = ffmpeg.probe(input_path)
    # print(f"{video_info=}")
    raise KeyError("VIDEO НЕ ИМЕЕТ АУДИО! ПОПРАВИТЬ")
    assert "123" == "2133"
    duration = float(video_info["format"]["duration"])
    assert duration == end_time.total_seconds() - start_time.total_seconds()

    if os.path.exists(path=input_path):
        os.remove(path=input_path)


# pytest tests/worker/test_worker.py::test_compress_ok -v -s
def test_compress_ok(test_video: Iterator[Path]) -> None:
    # Arrange
    t = TaskDTO(TaskCompressParamsDTO(compress_level=CompressLevel.MEDIUM))
    task_type = TaskType.COMPRESSION
    arrange_size_input_bytes = len(test_video.read_bytes()) / (1024 * 1024)

    # Act
    uc = VideoEditingUsecase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t, task_type=task_type)

    # Assert

    res_size_bytes = len(res) / (1024 * 1024)
    assert arrange_size_input_bytes >= res_size_bytes * 2


# pytest tests/worker/test_worker.py::test_join_ok -v -s
@pytest.mark.parametrize("test_video_list", [2], indirect=True)
def test_join_ok(test_video_list: Iterator[list[Path]]) -> None:
    # Arrange
    video_a, video_b = test_video_list[0], test_video_list[1]
    vr_1 = VideoRefDTO(video_id="1", video_bytes=video_a.read_bytes(), order=1)
    vr_2 = VideoRefDTO(video_id="2", video_bytes=video_b.read_bytes(), order=2)
    videos = TaskJoiningParamsDTO(videos=[vr_1, vr_2])
    task = TaskDTO(task=TaskJoiningParamsDTO(videos.videos))
    task_type = TaskType.VIDEO_JOINING

    video_a_info = ffmpeg.probe(video_a)
    video_b_info = ffmpeg.probe(video_b)

    duration_a = float(video_a_info["format"]["duration"])
    duration_b = float(video_b_info["format"]["duration"])

    arrange_duration = duration_a + duration_b

    # Act
    uc = VideoEditingUsecase()
    res = uc.execute(video_bytes=video_a.read_bytes(), task=task, task_type=task_type)

    # Assert
    input_path = bytes_to_file(res)

    video_info = ffmpeg.probe(input_path)
    res_duration = float(video_info["format"]["duration"])

    assert arrange_duration - 0.1 <= res_duration <= arrange_duration + 0.1
    if os.path.exists(path=input_path):
        os.remove(path=input_path)


# pytest tests/worker/test_worker.py::test_subtitles_ok -v -s
def test_subtitles_ok(test_video: Iterator[Path]) -> None:
    # Arrange
    first_sub = "Hello"
    second_sub = "World"
    text = f"""1
    00:00:00,000 --> 00:00:01,500
    {first_sub}

    2
    00:00:01,500 --> 00:00:02,000
    {second_sub}
    """
    srt_text = text.encode("utf-8")

    task = TaskSubtitlesParamsDTO(srt_bytes=srt_text)
    t = TaskDTO(task=task)
    task_type = TaskType.SUBTITLING

    # Act
    uc = VideoEditingUsecase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t, task_type=task_type)

    # Assert
    input_path = bytes_to_file(res)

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
    srt_text = out_srt_bytes.decode("utf-8", errors="replace")

    blocks = [b.strip() for b in srt_text.strip().split("\n\n") if b.strip()]
    assert len(blocks) == 2
    assert first_sub in blocks[0]
    assert second_sub in blocks[1]
