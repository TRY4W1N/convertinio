import ffmpeg

from worker.domain.dto.task import TaskSubtitlesParamsDTO


def subtitling_video(
    *,
    subtitle_path: str,
    task: TaskSubtitlesParamsDTO,
    input_filepath: str,
    out_path: str,
) -> str:
    try:
        with open(subtitle_path, "wb") as srt:
            srt.write(task.srt_bytes)
    except Exception as e:
        raise RuntimeError(f"Writing subtitle file failed: {str(e)}") from e

    in_vid = ffmpeg.input(input_filepath)
    in_sub = ffmpeg.input(subtitle_path, f="srt")

    stmt = ffmpeg.output(
        in_vid, in_sub, out_path, vcodec="copy", acodec="copy", scodec="mov_text"
    ).overwrite_output()
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
    return out_path
