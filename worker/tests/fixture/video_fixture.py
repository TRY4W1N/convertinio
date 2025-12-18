import uuid
from pathlib import Path

import cv2
import ffmpeg
import numpy

from worker.src.worker.domain.enum.task import VideoFormat
from worker.src.worker.infrastructure.ffmpeg_processing.operations.audio_silence import (
    impose_silence_audio_with_ffmpeg,
)
from worker.src.worker.infrastructure.ffmpeg_processing.probe import get_video_params
from worker.tests.dto import VideoParamertsTestDTO


def get_default_video_params() -> VideoParamertsTestDTO:
    return VideoParamertsTestDTO(
        video_format=VideoFormat.MP4,
        fps=30,
        height=240,
        width=320,
        duration=3,
        is_silent=False,
    )


def create_test_video(
    *, tmp_dir: Path, video_params: VideoParamertsTestDTO | None = None
) -> str:
    if video_params is None:
        video_params = get_default_video_params()

    vn = uuid.uuid4()
    video_path = tmp_dir / f"{vn}_video.{video_params.video_format}"
    video_path_str = video_path.as_posix()
    final_path = tmp_dir / f"{vn}.{video_params.video_format}"

    # VIDEO
    fourcc = cv2.VideoWriter.fourcc(*"mp4v")
    out = cv2.VideoWriter(
        video_path_str,
        fourcc,
        video_params.fps,
        (video_params.width, video_params.height),
    )

    for i in range(video_params.duration * video_params.fps):
        frame = numpy.full(
            (video_params.height, video_params.width, 3),
            (i % 255, (i * 2) % 255, (i * 3) % 255),
            dtype=numpy.uint8,
        )
        out.write(frame)
    out.release()

    in_video = ffmpeg.input(video_path_str)
    try:
        (
            ffmpeg.output(
                in_video,
                str(final_path),
                vcodec="copy",
                shortest=None,
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
    except Exception as err:
        stderr = (
            err.stderr.decode("utf-8", errors="ignore") if hasattr(err, "stderr") else ""
        )
        raise RuntimeError(f"FFmpeg failed:\n{stderr}") from err

    if not video_params.is_silent:
        info = get_video_params(video_path=video_path_str)
        info.video_params.video_format = video_params.video_format
        video_path_str = impose_silence_audio_with_ffmpeg(
            input_filepath=video_path_str, workdir=tmp_dir.as_posix(), video_params=info
        )
    return video_path_str


def create_test_video_list(
    *,
    tmp_dir: Path,
    amount: int | None = None,
    video_list_params: list[VideoParamertsTestDTO] | None = None,
) -> list[str]:
    if amount is None:
        amount = 2
    if video_list_params is None:
        video_list_params = []
        for _ in range(amount):
            video_list_params.append(get_default_video_params())

    res = []
    for params in video_list_params:
        video_path = create_test_video(tmp_dir=tmp_dir, video_params=params)
        res.append(video_path)
    return res
