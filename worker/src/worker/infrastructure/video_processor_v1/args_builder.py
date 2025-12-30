from typing import Any

from worker.infrastructure.video_processor_v1.dto.video import AudioParams, VideoParams


def get_video_kwargs(
    video_params: VideoParams,
) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    filters = []
    output_kwargs = {}

    output_kwargs["vcodec"] = video_params.vcodec

    if video_params.video_bitrate:
        bitrate = video_params.video_bitrate
        output_kwargs.update(
            {
                "b:v": bitrate,
                "maxrate": bitrate,
                "minrate": bitrate,
                "bufsize": f"{int(bitrate) * 2}",
            }
        )

    if video_params.pix_fmt:
        output_kwargs["pix_fmt"] = video_params.pix_fmt

    if video_params.r:
        try:
            if "/" in video_params.r:
                # fps format can be like "180/30"
                num, den = map(int, video_params.r.split("/"))
                fps = num / den if den != 0 else 0
            else:
                fps = float(video_params.r)
            output_kwargs["r"] = str(int(fps))
        except Exception as e:
            raise ValueError(f"can't get fps from video params {e=}") from e

    if video_params.has_b_frames is not None:
        output_kwargs["bf"] = str(int(video_params.has_b_frames))

    if video_params.profile:
        output_kwargs["profile:v"] = video_params.profile

    if video_params.level:
        output_kwargs["level"] = video_params.level

    if video_params.width and video_params.height:
        filters.append(("scale", f"{video_params.width} {video_params.height}"))

    if video_params.aspect:
        filters.append(("setdar", video_params.aspect.replace(":", "/")))

    if video_params.sample_aspect_ratio:
        filters.append(("setsar", video_params.sample_aspect_ratio.replace(":", "/")))
    return filters, output_kwargs


def get_audio_kwargs(*, audio_params: AudioParams) -> dict[str, Any]:
    kwargs = {}

    if audio_params:
        ap = audio_params

        if ap.acodec:
            kwargs["acodec"] = ap.acodec
        if ap.audio_bitrate:
            kwargs["b:a"] = ap.audio_bitrate
        if ap.ar:
            kwargs["ar"] = ap.ar
        if ap.channel_layout:
            kwargs["channel_layout"] = ap.channel_layout

    return kwargs
