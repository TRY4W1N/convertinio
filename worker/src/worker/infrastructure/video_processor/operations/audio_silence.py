import os
import uuid

import ffmpeg

from worker.src.worker.domain.dto.video import VideoParamsDTO


def impose_silence_audio_with_ffmpeg(
    *, input_filepath: str, workdir: str, video_params: VideoParamsDTO
) -> str:
    # Use the smalliest params for silent audio
    default_bitrate = "96000"
    default_ar = "22050"

    ap = video_params.audio_params
    if ap is None:
        audio_bitrate = default_bitrate
        ar = default_ar
    else:
        audio_bitrate = ap.audio_bitrate or default_bitrate
        ar = ap.ar or default_ar

    audio_params = {
        "b:a": audio_bitrate,
        "ar": ar,
    }

    out_filename = f"{uuid.uuid4().hex}.{video_params.video_params.video_format}"
    output_path = os.path.join(workdir, out_filename)

    fltr = "lavfi"  # Use lavfi to generate silence via ffmpeg anullsrc filter
    vd = video_params.video_params.video_duration

    silent = ffmpeg.input(
        f"anullsrc=channel_layout=stereo:sample_rate={audio_params['ar']}",
        format=fltr,
        t=vd,
    )

    cmd = ffmpeg.output(
        ffmpeg.input(input_filepath),
        silent,
        output_path,
        vcodec="copy",
        acodec="aac",  # standart audio codec for all audio and for silent also
        **audio_params,
    )
    try:
        cmd.run(capture_stdout=True, capture_stderr=True)

    except Exception as err:
        if os.path.exists(output_path):
            os.remove(output_path)
        raise RuntimeError(
            f"ffmpeg failed: {
                err.stderr.decode() if hasattr(err, 'stderr') else str(err)
            }"
        ) from err
    return output_path
