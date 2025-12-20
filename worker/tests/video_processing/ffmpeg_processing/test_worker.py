import datetime
import os
from collections.abc import Callable

import ffmpeg
import magic
from common.domain import enums

from tests.dto import VideoParametersTestDTO
from tests.video_processing.utils import read_file, write_file
from worker.domain.dto.task import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskJoiningParamsDTO,
    TaskSubtitlesParamsDTO,
    VideoRefDTO,
)
from worker.domain.enum.task import CompressLevel, VideoFormat
from worker.infrastructure.video_processor.const import mime_to_ext
from worker.infrastructure.video_processor.processor import VideoProcessorFFmpeg


# pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_convertation_ok -v -s # noqa: E501
def test_convertation_ok(create_test_video: Callable[..., str], tmp_path: str) -> None:
    tv = create_test_video(tmp_dir=tmp_path)

    format_to = VideoFormat.AVI.value
    task = TaskConvertParamsDTO(from_fmt=VideoFormat.MP4.value, to_fmt=format_to)
    task_type = enums.TaskType.CONVERTATION
    video_bytes = read_file(tv)
    # Act
    uc = VideoProcessorFFmpeg()
    res = uc.process(video_bytes=video_bytes, task=task, task_type=task_type)

    assert isinstance(res, bytes)

    mime = magic.from_buffer(buffer=res, mime=True)
    main, _, res_video_mime = mime.partition("/")

    assert main == "video"

    res_video_format = mime_to_ext[res_video_mime]
    assert res_video_format == format_to


# pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_cut_ok -v -s # noqa: E501
def test_cut_ok(create_test_video: Callable[..., str], tmp_dir: str) -> None:
    # Arrange
    tv = create_test_video(tmp_dir=tmp_dir)

    start_time = datetime.timedelta(seconds=1)
    end_time = datetime.timedelta(seconds=2)
    task = TaskCuttingParamsDTO(start_time=start_time, end_time=end_time)
    task_type = enums.TaskType.VIDEO_CUTTING
    video_bytes = read_file(filepath=tv)

    # Act
    uc = VideoProcessorFFmpeg()
    res = uc.process(video_bytes=video_bytes, task=task, task_type=task_type)

    assert isinstance(res, bytes)

    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    video_info = ffmpeg.probe(input_path)
    duration = float(video_info["format"]["duration"])

    assert duration == end_time.total_seconds() - start_time.total_seconds()


# pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_compress_ok -v -s # noqa: E501
def test_compress_ok(create_test_video: Callable[..., str], tmp_dir: str) -> None:
    # Arrange
    tv = create_test_video(tmp_dir=tmp_dir)
    t = TaskCompressParamsDTO(compress_level=CompressLevel.MEDIUM)
    task_type = enums.TaskType.COMPRESSION
    video_bytes = read_file(filepath=tv)
    arrange_size_input_bytes = len(video_bytes) / (1024 * 1024)

    # Act
    uc = VideoProcessorFFmpeg()
    res = uc.process(video_bytes=video_bytes, task=t, task_type=task_type)

    # Assert

    res_size_bytes = len(res) / (1024 * 1024)
    assert arrange_size_input_bytes >= res_size_bytes * 2


# # pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_subtitles_ok -v -s # noqa: E501
def test_subtitles_ok(create_test_video: Callable[..., str], tmp_dir: str) -> None:
    # Arrange
    tv = create_test_video(tmp_dir=tmp_dir)
    # Arrange
    hello = "Hello"
    world = "World"
    first_sub = f"Dialogue: 0,0:00:00.00,0:00:01.50,Default,,0,0,0,,{hello}"
    second_sub = f"Dialogue: 0,0:00:01.50,0:00:02.00,Default,,0,0,0,,{world}"
    text = first_sub + "\n" + second_sub
    srt_text = text.encode("utf-8")

    task = TaskSubtitlesParamsDTO(
        info_bytes=srt_text,
        font_size=40,
        primary_color="&H000000FF",
    )
    task_type = enums.TaskType.SUBTITLING
    video_bytes = read_file(tv)

    # Act
    uc = VideoProcessorFFmpeg()
    res = uc.process(video_bytes=video_bytes, task=task, task_type=task_type)

    # Assert
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")

    res_video_info = ffmpeg.probe(input_path)
    subtitle_streams = [
        s for s in res_video_info["streams"] if s.get("codec_type") == "subtitle"
    ]
    assert len(subtitle_streams) == 1
    """
    pipe:1 - write to stdout, but not in a file
    srt - out format is srt (subrip subtitle)
    """
    out_srt_bytes, _ = (
        ffmpeg.input(input_path)
        .output("pipe:1", format="srt", map="0:s:0")
        .run(capture_stdout=True, capture_stderr=True)
    )
    srt_text = out_srt_bytes.decode("utf-8", errors="replace")

    blocks = [b.strip() for b in srt_text.strip().split("\n\n") if b.strip()]
    assert len(blocks) == 2
    assert hello in blocks[0]
    assert world in blocks[1]


# pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_join_save_quality_false_ok -v -s # noqa: E501
def test_join_save_quality_false_ok(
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
    videos = TaskJoiningParamsDTO(videos=[vr], save_quality=False)
    task = TaskJoiningParamsDTO(videos=videos.videos, save_quality=False)
    task_type = enums.TaskType.VIDEO_JOINING

    video_a_info = ffmpeg.probe(main_video)
    video_b_info = ffmpeg.probe(video_add)

    duration_a = float(video_a_info["format"]["duration"])
    duration_b = float(video_b_info["format"]["duration"])

    arrange_duration = duration_a + duration_b

    # Act
    uc = VideoProcessorFFmpeg()
    res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

    # Assert
    input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")
    video_info = ffmpeg.probe(input_path)
    res_duration = float(video_info["format"]["duration"])

    """
    because ffmpeg.probe gives a video duration from ex. 18.33s to 18.3s
    sometimes we can get uncorrect round of time
    """
    assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
    if os.path.exists(path=input_path):
        os.remove(path=input_path)


# pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_join_save_quality_true_ok -v -s  # noqa: E501
# def test_join_save_quality_true_ok(tmp_dir: str) -> None:
#     # Arrange
#     tempfile_dir = str(tmp_dir)
#     current = Path(__file__).parent
#     root = current.parent.parent
#     main_video_path = root / "asserts/video/video_1.MP4"
#     video_add_path = root / "asserts/video/video_2.MOV"

#     v_a_bytes = read_file(str(main_video_path))
#     v_b_bytes = read_file(str(video_add_path))
#     vr = VideoRefDTO(video_bytes=v_b_bytes, order=1)
#     task = TaskJoiningParamsDTO(videos=[vr], save_quality=True)

#     task_type = enums.TaskType.VIDEO_JOINING
#     video_a_info = ffmpeg.probe(main_video_path)
#     video_b_info = ffmpeg.probe(video_add_path)

#     duration_a = float(video_a_info["format"]["duration"])
#     duration_b = float(video_b_info["format"]["duration"])

#     arrange_duration = duration_a + duration_b

#     # Act
#     uc = VideoProcessorFFmpeg()
#     res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

#     # Assert
#     input_path = write_file(tmp_dir=tempfile_dir, content=res, file_ext="mp4")

#     video_info = ffmpeg.probe(input_path)
#     res_duration = float(video_info["format"]["duration"])

#     """
#     because ffmpeg.probe gives a video duration from ex. 18.33s to 18.3s
#     sometimes we can get uncorrect round of time
#     """
#     assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
#     if os.path.exists(path=input_path):
#         os.remove(path=input_path)


# ТЕСТ ЧИСТО ЧТОБЫ КОНКРЕТНЫЕ ВИДЕО ПОСМОТРЕТЬ КАК СОЕДИНЯТСЯ
#   pytest tests/video_processing/ffmpeg_processing/test_worker.py::test_join_ok_2 -v -s
# def test_join_ok_2(tmp_dir: Path) -> None:
#     # Arrange
#     "можешь сюда вставить 2 видоса по путям и посмотреть результат"
#     main_vid = "/home/punk_rock/Рабочий стол/текстовые/IMG_3062.MP4"
#     add_vid = "/home/punk_rock/Рабочий стол/текстовые/IMG_0079.MOV"
#     v_a_bytes = read_file(main_vid)
#     v_b_bytes = read_file(add_vid)
#     vr = VideoRefDTO(video_bytes=v_b_bytes, order=2)
#     task = TaskJoiningParamsDTO(videos=[vr], save_quality=True)
#     task_type = enums.TaskType.VIDEO_JOINING
#     video_a_info = ffmpeg.probe(main_vid)
#     video_b_info = ffmpeg.probe(add_vid)

#     duration_a = float(video_a_info["format"]["duration"])
#     duration_b = float(video_b_info["format"]["duration"])
#     arrange_duration = duration_a + duration_b

#     # Act
#     uc = VideoProcessorFFmpeg()
#     res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

#     # Assert
#     input_path = write_file(tmp_dir=tmp_dir, content=res, file_ext="mp4")

#     video_info = ffmpeg.probe(input_path)
#     res_duration = float(video_info["format"]["duration"])

#     # Эти 3 строчки чисто чтобы на рабочий стол сохранить видео и посмотреть его
#     desktop = os.path.join(os.path.expanduser("~"), "Рабочий стол")
#     dst = os.path.join(desktop, os.path.basename(input_path))
#     shutil.copy(input_path, dst)

#     assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
#     if os.path.exists(path=input_path):
#         os.remove(path=input_path)
