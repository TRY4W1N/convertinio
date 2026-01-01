from datetime import timedelta

import ffmpeg

from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams


def cutting_video(
    *,
    input_filepath: str,
    output_path: str,
    start_time: timedelta,
    end_time: timedelta,
    video_params: VideoParams,
    audio_params: AudioParams | None,
) -> str:
    start = start_time.total_seconds()
    duration = end_time.total_seconds() - start

    if audio_params is None or not isinstance(audio_params.acodec, str):
        acodec = "aac"
    else:
        acodec = audio_params.acodec

    stmt = (
        ffmpeg.input(input_filepath, ss=start)
        .output(
            output_path,
            t=duration,
            vcodec=video_params.vcodec,
            acodec=acodec,
        )
        .overwrite_output()
    )
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)

    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg cut failed: {msg}") from e
    return output_path
