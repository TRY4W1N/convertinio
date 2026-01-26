import os
import shutil
import tempfile
import uuid
from collections.abc import Callable, Generator
from pathlib import Path

import cv2
import ffmpeg
import numpy as np
import pytest
from common.domain.enums import VideoFormat

from tests.integration.infrastructure.video_processor_v1.dto import (
    VideoParametersTestDTO,
)
from worker.infrastructure.video_processor_v1.tools.audio_silence import (
    impose_silence_audio_with_ffmpeg,
)
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import get_video_info


@pytest.fixture(scope="function")
def tmp_dir() -> Generator[str, None, None]:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    yield tmp_dir.as_posix()
    try:
        shutil.rmtree(tmp_dir)
    except Exception as e:
        raise RuntimeError(f"Deleting directory err {e=}") from e

    if os.path.exists(tmp_dir):
        raise RuntimeError(f"Temp dir {tmp_dir} was not deleted")


@pytest.fixture
def default_video_params() -> VideoParametersTestDTO:
    return VideoParametersTestDTO(
        video_format=VideoFormat.MP4.value,
        fps=30,
        height=240,
        width=320,
        duration=3,
        is_silent=False,
    )


@pytest.fixture
def create_test_video(
    default_video_params: VideoParametersTestDTO,
) -> Callable[..., str]:
    def _create_test_video(
        tmp_dir: str, video_params: VideoParametersTestDTO | None = None
    ) -> str:
        if video_params is None:
            video_params = default_video_params

        vn = uuid.uuid4().hex
        video_path: str = str(tmp_dir) + f"/{vn}_video.{video_params.video_format}"
        final_path: str = str(tmp_dir) + f"/{vn}.{video_params.video_format}"

        fourcc = cv2.VideoWriter.fourcc(*"mp4v")
        out = cv2.VideoWriter(
            video_path,
            fourcc,
            video_params.fps,
            (video_params.width, video_params.height),
        )

        if not out.isOpened():
            raise RuntimeError("cv2.VideoWriter failed to open")

        for i in range(video_params.duration * video_params.fps):
            frame = np.full(
                (video_params.height, video_params.width, 3),
                (i % 255, (i * 2) % 255, (i * 3) % 255),
                dtype=np.uint8,
            )
            out.write(frame)
        out.release()

        try:
            (
                ffmpeg.output(
                    ffmpeg.input(video_path),
                    final_path,
                    vcodec="copy",
                    shortest=None,
                )
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
        except Exception as err:
            stderr = (
                err.stderr.decode("utf-8", errors="ignore")
                if hasattr(err, "stderr")
                else ""
            )
            raise RuntimeError(f"FFmpeg failed:\n{stderr}") from err

        if not video_params.is_silent:
            info = get_video_info(input_path=video_path)
            output_path = str(tmp_dir) + f"/{vn}_output_path.{video_params.video_format}"
            video_path = impose_silence_audio_with_ffmpeg(
                input_filepath=video_path,
                workdir=tmp_dir,
                output_path=output_path,
                video_params=info,
            )
        return video_path

    return _create_test_video


@pytest.fixture
def create_test_video_list(
    create_test_video: Callable[..., str],
) -> Callable[..., list[str]]:
    def _create_list(
        tmp_dir: str,
        amount: int = 2,
        video_list_params: list[VideoParametersTestDTO] | None = None,
    ) -> list[str]:
        res: list[str] = []
        if video_list_params is None:
            for _ in range(amount):
                path = create_test_video(tmp_dir=tmp_dir)
                res.append(path)
        else:
            for params in video_list_params:
                path = create_test_video(tmp_dir=tmp_dir, video_params=params)
                res.append(path)
        return res

    return _create_list
