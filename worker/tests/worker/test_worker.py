import os
import ffmpeg
import pytest
import magic
import random

from worker.src.enum.enum import VideoPreset
from worker.tests.const import mime_to_ext
from worker.src.usecase.worker import WorkerUseCase
from worker.tests.fixture.video_fixture import test_video, test_video_list
from worker.src.dto.task import SubtitleLineDTO, TaskCompressParamsDTO, TaskCuttingParamsDTO, TaskDTO, TaskConvertParamsDTO, TaskJoiningParamsDTO, TaskSubtitlesParamsDTO
from worker.tests.worker.utils import bytes_to_file


# pytest tests/worker/test_worker.py::test_convertation_ok -v -s
def test_convertation_ok(test_video):
    # Arrange
    format_to = "avi"
    t = TaskDTO(task=TaskConvertParamsDTO(from_fmt="mp4", to_fmt=format_to))
    
    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t)

    assert isinstance(res, bytes)
    
    mime = magic.from_buffer(buffer=res, mime=True)
    main, _, res_video_mime = mime.partition("/")

    assert main == "video"

    res_video_format = mime_to_ext[res_video_mime]
    assert res_video_format == format_to


# pytest tests/worker/test_worker.py::test_cut_ok -v -s
def test_cut_ok(test_video):
    # Arrange
    cut_from = 1.0
    cut_to = 2.0
    t = TaskDTO(task=TaskCuttingParamsDTO(cut_from=cut_from, cut_to=cut_to))    

    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t)

    assert isinstance(res, bytes)

    input_path = bytes_to_file(res)

    video_info = ffmpeg.probe(input_path)
    duration = float(video_info["format"]["duration"])
    assert duration == cut_to - cut_from

    if os.path.exists(path=input_path):
        os.remove(path=input_path)


# pytest tests/worker/test_worker.py::test_compress_ok -v -s
def test_compress_ok(test_video):
    # Arrange
    crf = random.randint(0, 51)
    present = random.choice(list(VideoPreset))
    bitrate_kbps = random.randint(500, 5000)
    bitrate = f"{bitrate_kbps}k"
    t = TaskDTO(TaskCompressParamsDTO(crf=crf, preset=present, bitrate=bitrate))

    arrange_size_input_bytes = len(test_video.read_bytes()) / (1024*1024)

    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t)

    # Assert

    res_size_bytes = len(res) / (1024*1024)
    assert arrange_size_input_bytes >= res_size_bytes * 2


# pytest tests/worker/test_worker.py::test_join_ok -v -s
@pytest.mark.parametrize("test_video_list", [2], indirect=True)
def test_join_ok(test_video_list):
    # Arrange
    video_a, video_b = test_video_list[0], test_video_list[1]
    task = TaskDTO(task=TaskJoiningParamsDTO(video_bytes=video_b.read_bytes()))

    video_a_info = ffmpeg.probe(video_a)
    video_b_info = ffmpeg.probe(video_b)

    duration_a = float(video_a_info["format"]["duration"])
    duration_b = float(video_b_info["format"]["duration"])

    arrange_duration = duration_a + duration_b

    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=video_a.read_bytes(), task=task)

    #Assert
    input_path = bytes_to_file(res)

    video_info = ffmpeg.probe(input_path)
    res_duration = float(video_info["format"]["duration"])

    assert arrange_duration - 0.1 <= res_duration <= arrange_duration + 0.1
    if os.path.exists(path=input_path):
        os.remove(path=input_path)


# pytest tests/worker/test_worker.py::test_subtitles_ok -v -s
def test_subtitles_ok(test_video):
    # Arrange
    sub_1 = "first"
    subtitle_1 = SubtitleLineDTO(start=0.1, end=1.0, text=sub_1)

    sub_2 = "second"
    subtitle_2 = SubtitleLineDTO(start=1.0, end=2.0, text=sub_2)

    task = TaskSubtitlesParamsDTO(lines=[subtitle_1, subtitle_2])
    t = TaskDTO(task=task)

    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=test_video.read_bytes(), task=t)

    # Assert
    input_path = bytes_to_file(res)

    res_video_info = ffmpeg.probe(input_path)
    subtitle_streams = [s for s in res_video_info["streams"] if s.get("codec_type") == "subtitle"]
    assert len(subtitle_streams) == 1

    out_srt_bytes, _ = (
        ffmpeg
        .input(input_path)
        .output('pipe:1', format='srt', map='0:s:0') 
        .run(capture_stdout=True, capture_stderr=True)
    )
    srt_text = out_srt_bytes.decode('utf-8', errors='replace')

    blocks = [b.strip() for b in srt_text.strip().split('\n\n') if b.strip()]
    assert len(blocks) == 2
    assert "first" in blocks[0]
    assert "second" in blocks[1]