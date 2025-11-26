import os
import tempfile
import uuid
from collections.abc import Iterator
from pathlib import Path

import cv2
import ffmpeg
import numpy
import pytest
from _pytest.fixtures import SubRequest
from scipy.io.wavfile import write as wav_write


@pytest.fixture(scope="session")
def test_video(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Path]:
    tmp_dir = tmp_path_factory.mktemp("data")
    vn = uuid.uuid4()

    video_path = tmp_dir / f"{vn}_video.mp4"
    audio_path = tmp_dir / f"{vn}_audio.wav"
    final_path = tmp_dir / f"{vn}.mp4"

    # VIDEO
    fourcc = cv2.VideoWriter.fourcc(*"mp4v")
    out = cv2.VideoWriter(str(video_path), fourcc, 30, (320, 240))

    duration = 3

    for i in range(duration * 30):  # 30 fps
        frame = numpy.full(
            (240, 320, 3), (i % 255, (i * 2) % 255, (i * 3) % 255), dtype=numpy.uint8
        )
        out.write(frame)
    out.release()

    # AUDIO
    sample_rate = 44100
    duration = 3
    noise = numpy.random.normal(0, 1, sample_rate * duration)
    noise = (noise * 2**15).astype(numpy.int16)  # to 16-bit format
    wav_write(str(audio_path), sample_rate, noise)

    in_video = ffmpeg.input(str(video_path))
    in_audio = ffmpeg.input(str(audio_path))
    (
        ffmpeg.output(
            in_video,
            in_audio,
            str(final_path),
            vcodec="copy",
            acodec="aac",
            shortest=None,
        )
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True)
    )

    yield final_path

    for p in (video_path, audio_path, final_path):
        try:
            if p.exists():
                os.remove(p)
        except Exception:
            pass


@pytest.fixture(scope="session")
def test_video_list(request: SubRequest) -> Iterator[list[Path]]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="data-"))

    videos_path_list: list[Path] = []
    amount = request.param
    for i in range(amount):
        vn = uuid.uuid4()
        video_path = tmp_dir / f"{vn}.mp4"

        fourcc = cv2.VideoWriter.fourcc(*"mp4v")  # mp4 video
        out = cv2.VideoWriter(
            filename=str(video_path), fourcc=fourcc, fps=30, frameSize=(320, 240)
        )
        for i in range(90):  # 3 sec * 30fps
            frame = numpy.full(
                (240, 320, 3), (i % 255, (i * 2) % 255, (i * 3) % 255), dtype=numpy.uint8
            )
            out.write(frame)
        out.release()

        videos_path_list.append(video_path)

    yield videos_path_list

    for path in videos_path_list:
        if path.exists():
            os.remove(path=path)
