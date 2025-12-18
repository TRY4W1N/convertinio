import os
from datetime import timedelta

import ffmpeg

from worker.src.worker.domain.dto.video import AudioParams, VideoParamsDTO


def cutting_video(
    *,
    input_filepath: str,
    output_path: str,
    video_params: VideoParamsDTO,
    start_time: timedelta,
    end_time: timedelta,
) -> str:
    start = start_time.total_seconds()
    duration = end_time.total_seconds() - start

    assert isinstance(video_params.audio_params, AudioParams)
    assert isinstance(video_params.audio_params.acodec, str)
    stmt = (
        ffmpeg.input(input_filepath, ss=start)
        .output(
            output_path,
            t=duration,
            vcodec=video_params.video_params.vcodec,
            acodec=video_params.audio_params.acodec,
        )
        .overwrite_output()
    )
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
        return output_path

    except ffmpeg.Error as e:
        if os.path.exists(output_path):
            os.remove(output_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg cut failed: {msg}") from e
