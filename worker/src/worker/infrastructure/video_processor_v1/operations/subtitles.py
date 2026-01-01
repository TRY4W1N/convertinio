import ffmpeg

from worker.domain.dto.task_v1 import TaskSubtitlesParamsDTO
from worker.infrastructure.video_processor_v1.dto.video import VideoParams


def prepare_ass_header(*, task: TaskSubtitlesParamsDTO) -> str:
    """
    Format position equal to Style position
    Example: For SecondaryColour value is Style 5 position
    """

    ass_header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,{task.font_name},{task.font_size},{task.primary_color},"
        f"&H000000FF,{task.outline_color},&H64000000,0,0,0,0,100,100,0,0,1,"
        f"{task.outline},{task.shadow},{task.alignment},10,10,10,1\n"
        "\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text\n"
    )
    return ass_header


def subtitling_video(
    *,
    subtitle_path: str,
    task: TaskSubtitlesParamsDTO,
    input_filepath: str,
    out_path: str,
    video_params: VideoParams,
) -> str:
    ass_header = prepare_ass_header(task=task)
    ass_events = task.info_bytes.decode("utf-8")

    try:
        with open(subtitle_path, "w", encoding="utf-8") as f:
            f.write(ass_header + ass_events)
    except Exception as e:
        raise RuntimeError(f"Writing ASS file failed: {str(e)}") from e

    in_vid = ffmpeg.input(input_filepath)
    in_ass = ffmpeg.input(subtitle_path)

    stmt = ffmpeg.output(
        in_vid,
        in_ass,
        out_path,
        vcodec=video_params.vcodec,
        acodec="copy",
        scodec="ass",
    ).overwrite_output()

    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg ASS muxing failed: {msg}") from e
    return out_path
