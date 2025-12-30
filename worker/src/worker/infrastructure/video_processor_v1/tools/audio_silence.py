import os
import uuid

import ffmpeg

from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams


def impose_silence_audio_with_ffmpeg(
    *,
    input_filepath: str,
    workdir: str,
    video_params: VideoParams,
    audio_params: AudioParams | None,
) -> str:
    # Use the smallest params for silent audio
    default_bitrate = "96000"
    default_ar = "22050"

    if audio_params is None:
        audio_bitrate = default_bitrate
        ar = default_ar
    else:
        audio_bitrate = audio_params.audio_bitrate or default_bitrate
        ar = audio_params.ar or default_ar

    out_filename = f"{uuid.uuid4().hex}.{video_params.video_format}"
    output_path = os.path.join(workdir, out_filename)

    fltr = "lavfi"  # Use lavfi to generate silence via ffmpeg anullsrc filter
    vd = video_params.video_duration

    audio_kwargs = {
        "b:a": audio_bitrate,
        "ar": ar,
    }
    silent = ffmpeg.input(
        f"anullsrc=channel_layout=stereo:sample_rate={audio_kwargs['ar']}",
        format=fltr,
        t=vd,
    )

    cmd = ffmpeg.output(
        ffmpeg.input(input_filepath),
        silent,
        output_path,
        vcodec="copy",
        acodec="aac",  # standard audio codec for all audio and for silent also
        **audio_kwargs,
    )
    try:
        cmd.run(capture_stdout=True, capture_stderr=True)

    except Exception as err:
        if os.path.exists(output_path):
            os.remove(output_path)
        stderr = (
            err.stderr.decode("utf-8", errors="ignore") if hasattr(err, "stderr") else ""
        )
        msg = stderr or str(err)
        raise RuntimeError(f"ffmpeg failed: {msg}") from err
    return output_path
