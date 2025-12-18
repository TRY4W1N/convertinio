import datetime
import os
import shutil
import tempfile
import uuid
from pathlib import Path

import ffmpeg
import magic

from worker.src.worker.domain.dto.task import (
    TaskCompressParamsDTO,
    TaskConvertParamsDTO,
    TaskCuttingParamsDTO,
    TaskDTO,
    TaskJoiningParamsDTO,
    TaskSubtitlesParamsDTO,
    VideoRefDTO,
)
from worker.src.worker.domain.enum.task import CompressLevel, TaskType, VideoFormat
from worker.src.worker.infrastructure.const import mime_to_ext
from worker.src.worker.infrastructure.video_processor.processor import (
    VideoProcessorFFmpeg,
)
from worker.tests.dto import VideoParamertsTestDTO
from worker.tests.fixture.video_fixture import create_test_video, create_test_video_list
from worker.tests.video_processing.utils import bytes_to_file, file_to_bytes


# pytest worker/tests/video_processing/ffmpeg/test_worker.py::test_convertation_ok -v -s
def test_convertation_ok() -> None:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    try:
        # Arrange
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tv = create_test_video(tmp_dir=tmp_dir)
        format_to = VideoFormat.AVI
        t = TaskDTO(
            task=TaskConvertParamsDTO(from_fmt=VideoFormat.MP4, to_fmt=format_to)
        )
        task_type = TaskType.CONVERTATION
        video_bytes = file_to_bytes(tv)
        # Act
        uc = VideoProcessorFFmpeg()
        res = uc.process(video_bytes=video_bytes, task=t, task_type=task_type)

        assert isinstance(res, bytes)

        mime = magic.from_buffer(buffer=res, mime=True)
        main, _, res_video_mime = mime.partition("/")

        assert main == "video"

        res_video_format = mime_to_ext[res_video_mime]
        assert res_video_format == format_to
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as e:
            raise RuntimeError(f"Deleting directory err {e=}") from e


# pytest worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_cut_ok -v -s  # noqa: E501
def test_cut_ok() -> None:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    try:
        # Arrange
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tv = create_test_video(tmp_dir=tmp_dir)

        start_time = datetime.timedelta(seconds=1)
        end_time = datetime.timedelta(seconds=2)
        t = TaskDTO(task=TaskCuttingParamsDTO(start_time=start_time, end_time=end_time))
        task_type = TaskType.VIDEO_CUTTING
        video_bytes = file_to_bytes(filepath=tv)

        # Act
        uc = VideoProcessorFFmpeg()
        res = uc.process(video_bytes=video_bytes, task=t, task_type=task_type)

        assert isinstance(res, bytes)

        input_path = bytes_to_file(tmp_dir=tmp_dir.as_posix(), b=res)
        video_info = ffmpeg.probe(input_path)
        duration = float(video_info["format"]["duration"])

        assert duration == end_time.total_seconds() - start_time.total_seconds()
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as e:
            raise OSError(f"Deleting directory err {e=}") from e


# pytest worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_compress_ok -v -s  # noqa: E501
def test_compress_ok() -> None:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    try:
        # Arrange
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tv = create_test_video(tmp_dir=tmp_dir)
        t = TaskDTO(TaskCompressParamsDTO(compress_level=CompressLevel.MEDIUM))
        task_type = TaskType.COMPRESSION
        video_bytes = file_to_bytes(filepath=tv)
        arrange_size_input_bytes = len(video_bytes) / (1024 * 1024)

        # Act
        uc = VideoProcessorFFmpeg()
        res = uc.process(video_bytes=video_bytes, task=t, task_type=task_type)

        # Assert

        res_size_bytes = len(res) / (1024 * 1024)
        assert arrange_size_input_bytes >= res_size_bytes * 2
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as e:
            raise OSError(f"Deleting directory err {e=}") from e


# pytest worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_subtitles_ok -v -s  # noqa: E501
def test_subtitles_ok() -> None:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    try:
        # Arrange
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tv = create_test_video(tmp_dir=tmp_dir)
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
        video_bytes = file_to_bytes(tv)

        # Act
        uc = VideoProcessorFFmpeg()
        res = uc.process(video_bytes=video_bytes, task=t, task_type=task_type)

        # Assert
        input_path = bytes_to_file(tmp_dir=tmp_dir.as_posix(), b=res)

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
        assert first_sub in blocks[0]
        assert second_sub in blocks[1]
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as e:
            raise OSError(f"Deleting directory err {e=}") from e


# pytest worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_join_save_quality_false_ok -v -s  # noqa: E501
def test_join_save_quality_false_ok() -> None:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    try:
        # Arrange
        tmp_dir.mkdir(parents=True, exist_ok=True)
        main_video_params = VideoParamertsTestDTO(
            video_format=VideoFormat.MP4,
            fps=60,
            height=1080,
            width=1920,
            duration=6,
            is_silent=False,
        )
        video_add_params = VideoParamertsTestDTO(
            video_format=VideoFormat.MOV,
            fps=30,
            height=240,
            width=320,
            duration=3,
            is_silent=False,
        )
        main_video, video_add = create_test_video_list(
            tmp_dir=tmp_dir, video_list_params=[main_video_params, video_add_params]
        )
        v_a_bytes = file_to_bytes(main_video)
        v_b_bytes = file_to_bytes(video_add)
        vr = VideoRefDTO(video_bytes=v_b_bytes, order=1)
        videos = TaskJoiningParamsDTO(videos=[vr], save_quality=False)
        task = TaskDTO(task=TaskJoiningParamsDTO(videos.videos))
        task_type = TaskType.VIDEO_JOINING

        video_a_info = ffmpeg.probe(main_video)
        video_b_info = ffmpeg.probe(video_add)

        duration_a = float(video_a_info["format"]["duration"])
        duration_b = float(video_b_info["format"]["duration"])

        arrange_duration = duration_a + duration_b

        # Act
        uc = VideoProcessorFFmpeg()
        res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

        # Assert
        input_path = bytes_to_file(tmp_dir=tmp_dir.as_posix(), b=res)

        video_info = ffmpeg.probe(input_path)
        res_duration = float(video_info["format"]["duration"])

        """
        because ffmpeg.probe gives a video duration from ex. 18.33s to 18.3s
        sometimes we can get uncorrect round of time
        """
        assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
        if os.path.exists(path=input_path):
            os.remove(path=input_path)
    finally:
        try:
            shutil.rmtree(tmp_dir)
        except Exception as e:
            raise OSError(f"Deleting directory err {e=}") from e


# pytest worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_join_save_quality_true_ok -v -s  # noqa: E501
# def test_join_save_quality_true_ok() -> None:
#     tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
#     try:
#         """
#         Этот тест будет падать, так как ffmpeg всегда включает mbtree.
#         mbtree алгоритм перераспределения битрейтов между кадрами в видео
#         Так как в тесте у меня создаётся чисто черное видео
#         без каких вообще либо изменений по кадрам
#         mbtree вызывает ошибку, с текстом, мол нечего перераспределять вообще
#         С нормальными видео тест не падает, смотри тест test_join_ok_2.
#         Как сделать не чёрное видео я пока не знаю.

#         output_kwargs["mbtree"] = "0" """
#         # Arrange
#         tmp_dir.mkdir(parents=True, exist_ok=True)
#         main_video_params = VideoParamertsTestDTO(
#             video_format="mp4",
#             fps=60,
#             height=1080,
#             width=1920,
#             duration=5,
#             is_silent=False,
#         )
#         video_add_params = VideoParamertsTestDTO(
#             video_format="mov",
#             fps=30,
#             height=240,
#             width=320,
#             duration=7,
#             is_silent=False,
#         )
#         main_video, video_add = create_test_video_list(
#             tmp_dir=tmp_dir, video_list_params=[main_video_params, video_add_params]
#         )
#         v_a_bytes = file_to_bytes(main_video)
#         v_b_bytes = file_to_bytes(video_add)
#         vr = VideoRefDTO(video_bytes=v_b_bytes, order=1)
#         videos = TaskJoiningParamsDTO(videos=[vr])
#         task = TaskDTO(
#             task=TaskJoiningParamsDTO(videos=videos.videos, save_quality=True)
#         )
#         task_type = TaskType.VIDEO_JOINING
#         video_a_info = ffmpeg.probe(main_video)
#         video_b_info = ffmpeg.probe(video_add)

#         duration_a = float(video_a_info["format"]["duration"])
#         duration_b = float(video_b_info["format"]["duration"])

#         arrange_duration = duration_a + duration_b

#         # Act
#         uc = VideoProcessorFFmpeg()
#         res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

#         # Assert
#         input_path = bytes_to_file(tmp_dir=tmp_dir, b=res)

#         video_info = ffmpeg.probe(input_path)
#         res_duration = float(video_info["format"]["duration"])

#         """
#         because ffmpeg.probe gives a video duration from ex. 18.33s to 18.3s
#         sometimes we can get uncorrect round of time
#         """
#         assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
#         if os.path.exists(path=input_path):
#             os.remove(path=input_path)
#     finally:
#         try:
#             shutil.rmtree(tmp_dir)
#         except Exception as e:
#             raise BaseExceptionGroup(f"Deleting directory err {e=}") from e


# ТЕСТ ЧИСТО ЧТОБЫ КОНКРЕТНЫЕ ВИДЕО ПОСМОТРЕТЬ КАК СОЕДИНЯТСЯ
# pytest \
#  worker/tests/video_processing/ffmpeg_processing/test_worker.py::test_join_ok_2 -v -s
# def test_join_ok_2() -> None:
#     tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
#     try:
#         tmp_dir.mkdir(parents=True, exist_ok=True)

#         "можешь сюда вставить 2 видоса по путям и посмотреть результат"
#         main_vid = "/home/punk_rock/Рабочий стол/текстовые/IMG_3062.MP4"
#         add_vid = "/home/punk_rock/Рабочий стол/текстовые/IMG_0079.MOV"
#         v_a_bytes = file_to_bytes(main_vid)
#         v_b_bytes = file_to_bytes(add_vid)
#         vr = VideoRefDTO(video_bytes=v_b_bytes, order=2)
#         videos = TaskJoiningParamsDTO(videos=[vr], save_quality=True)
#         task = TaskDTO(task=TaskJoiningParamsDTO(videos.videos))
#         task_type = TaskType.VIDEO_JOINING
#         task.task.save_quality = True
#         video_a_info = ffmpeg.probe(main_vid)
#         video_b_info = ffmpeg.probe(add_vid)

#         duration_a = float(video_a_info["format"]["duration"])
#         duration_b = float(video_b_info["format"]["duration"])
#         arrange_duration = duration_a + duration_b

#         # Act
#         uc = VideoProcessorFFmpeg()
#         res = uc.process(video_bytes=v_a_bytes, task=task, task_type=task_type)

#         # Assert
#         input_path = bytes_to_file(tmp_dir=tmp_dir, b=res)

#         video_info = ffmpeg.probe(input_path)
#         res_duration = float(video_info["format"]["duration"])

#         # Эти 3 строчки чисто чтобы на рабочий стол сохранить видео и посмотреть его
#         desktop = os.path.join(os.path.expanduser("~"), "Рабочий стол")
#         dst = os.path.join(desktop, os.path.basename(input_path))
#         shutil.copy(input_path, dst)

#         assert arrange_duration - 1 <= res_duration <= arrange_duration + 1
#         if os.path.exists(path=input_path):
#             os.remove(path=input_path)
#     finally:
#         try:
#             if os.path.exists(tmp_dir):
#                 shutil.rmtree(tmp_dir)
#         except Exception as e:
#             raise RuntimeError(f"Deleting directory err: {e}") from e
