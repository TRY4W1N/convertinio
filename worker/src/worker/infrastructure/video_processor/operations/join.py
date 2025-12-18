import ffmpeg


def join_video_demuxer(*, demuxer_list: str, output: str) -> str:
    try:
        (
            ffmpeg.input(demuxer_list, format="concat", safe="0")
            .output(
                output,
                c="copy",
                **{"avoid_negative_ts": "make_zero"},
                **{"fflags": "+genpts"},
            )
            .run(capture_stdout=True, capture_stderr=True)
        )
    except Exception as err:
        stderr = getattr(err, "stderr", None)
        msg = stderr.decode(errors="ignore") if stderr else str(err)
        raise RuntimeError(f"ffmpeg subtitles failed: {msg}") from err

    return output
