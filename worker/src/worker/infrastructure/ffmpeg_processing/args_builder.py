from typing import Any

from worker.src.worker.domain.dto.video import VideoParamsDTO


def get_video_kwargs(
    video_params: VideoParamsDTO,
) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    filters = []
    output_kwargs = {}

    vp = video_params.video_params

    output_kwargs["vcodec"] = vp.vcodec

    if vp.video_bitrate:
        bitrate = vp.video_bitrate
        output_kwargs.update(
            {
                "b:v": bitrate,
                "maxrate": bitrate,
                "minrate": bitrate,
                "bufsize": f"{int(bitrate) * 2}",
            }
        )

    if vp.pix_fmt:
        output_kwargs["pix_fmt"] = vp.pix_fmt

    if vp.r:
        try:
            if "/" in vp.r:
                "if fps format str = 180/30"
                num, den = map(int, vp.r.split("/"))
                fps = num / den if den != 0 else 0
            else:
                fps = float(vp.r)
            output_kwargs["r"] = str(int(fps))
        except Exception as e:
            raise ValueError(f"cant get fps from video params {e=}") from e

    if vp.has_b_frames is not None:
        output_kwargs["bf"] = str(int(vp.has_b_frames))

    if vp.profile:
        output_kwargs["profile:v"] = vp.profile

    if vp.level:
        output_kwargs["level"] = vp.level

    if vp.width and vp.height:
        filters.append(("scale", f"{vp.width} {vp.height}"))

    if vp.aspect:
        filters.append(("setdar", vp.aspect.replace(":", "/")))

    if vp.sample_aspect_ratio:
        filters.append(("setsar", vp.sample_aspect_ratio.replace(":", "/")))

    return filters, output_kwargs


def get_audio_kwargs(video_params: VideoParamsDTO) -> dict[str, Any]:
    kwargs = {}

    if video_params.audio_params:
        ap = video_params.audio_params

        if ap.acodec:
            kwargs["acodec"] = ap.acodec
        if ap.audio_bitrate:
            kwargs["b:a"] = ap.audio_bitrate
        if ap.ar:
            kwargs["ar"] = ap.ar
        if ap.channel_layout:
            kwargs["channel_layout"] = ap.channel_layout

    return kwargs
