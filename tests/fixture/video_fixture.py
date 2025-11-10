import pytest
import cv2
import os
import numpy


@pytest.fixture(scope="session")
def test_video(tmp_path_factory: pytest.TempPathFactory):
    # Video create
    tmp_dir = tmp_path_factory.mktemp("data")
    video_path = tmp_dir / "test_video.mp4"

    # Video gen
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


