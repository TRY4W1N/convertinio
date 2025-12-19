import ffmpeg


def convertation_video(*, input_filepath: str, output_path: str, to_fmt: str) -> str:
    stmt = (
        ffmpeg.input(input_filepath)
        .output(output_path, format=to_fmt)
        .overwrite_output()
    )
    try:
        stmt.run(capture_stdout=True, capture_stderr=True)
    except ffmpeg.Error as e:
        stderr = getattr(e, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(e)
        raise RuntimeError(f"ffmpeg convertation failed: {msg}") from e
    return output_path
