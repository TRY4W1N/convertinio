import tempfile
import pytest
import cv2
import os
import numpy

import uuid
from pathlib import Path


@pytest.fixture(scope="session")
def test_video(tmp_path_factory: pytest.TempPathFactory):
    tmp_dir = tmp_path_factory.mktemp("data")
    vn = uuid.uuid4()
    video_path = tmp_dir / f"{vn}.mp4"

    fourcc = cv2.VideoWriter.fourcc(*"mp4v") #mp4 video
    out = cv2.VideoWriter(filename=str(video_path), fourcc=fourcc, fps=30, frameSize=(320, 240))
    for i in range(90): # 3 sec * 30fps
        frame = numpy.full((240, 320, 3), (i % 255, (i*2) % 255, (i*3) %255), dtype=numpy.uint8)
        out.write(frame)
    out.release()

    yield video_path

    # Delete video
    if video_path.exists():
        os.remove(video_path)


@pytest.fixture(scope="session")
def test_video_list(request):
    tmp_dir = Path(tempfile.mkdtemp(prefix="data-"))

    videos_path_list: list[Path] = []
    amount = request.param
    for i in range(amount):
        vn = uuid.uuid4()
        video_path = tmp_dir / f"{vn}.mp4"

        fourcc = cv2.VideoWriter.fourcc(*"mp4v") #mp4 video
        out = cv2.VideoWriter(filename=str(video_path), fourcc=fourcc, fps=30, frameSize=(320, 240))
        for i in range(90): # 3 sec * 30fps
            frame = numpy.full((240, 320, 3), (i % 255, (i*2) % 255, (i*3) %255), dtype=numpy.uint8)
            out.write(frame)
        out.release()

        videos_path_list.append(video_path)

    yield videos_path_list

    for path in videos_path_list:
        if path.exists():
            os.remove(path=path)
