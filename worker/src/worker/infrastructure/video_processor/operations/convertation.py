import os

import ffmpeg


def convertating_video(*, input_filepath: str, output_path: str, to_fmt: str) -> str:
    stmt = (
        ffmpeg.input(input_filepath)
        .output(output_path, format=to_fmt)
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
        raise RuntimeError(f"ffmpeg convertation failed: {msg}") from e
