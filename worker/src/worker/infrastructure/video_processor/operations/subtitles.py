import os

import ffmpeg


def subtitling_video(
    *, subtitle_path: str, srt_bytes: bytes, input_filepath: str, out_path: str
) -> str:
    try:
        with open(subtitle_path, "wb") as srt:
            srt.write(srt_bytes)

        in_vid = ffmpeg.input(input_filepath)
        in_sub = ffmpeg.input(subtitle_path, f="srt")

        (
            ffmpeg.output(
                in_vid, in_sub, out_path, vcodec="copy", acodec="copy", scodec="mov_text"
            )
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )
        return out_path
    except ffmpeg.Error as e:
        if os.path.exists(out_path):
            os.remove(out_path)

        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from e
    finally:
        if os.path.exists(subtitle_path):
            os.remove(subtitle_path)
