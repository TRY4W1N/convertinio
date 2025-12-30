import magic

from worker.domain.enum.task import VideoFormat
from worker.infrastructure.video_processor_v1.const import mime_to_ext


def get_video_type(*, video_bytes: bytes) -> str:
    if video_bytes is None:
        raise ValueError("Video is absent")
    mime = magic.from_buffer(buffer=video_bytes, mime=True)
    main, _, video_mime = mime.partition("/")

    if main != "video":
        raise ValueError("Not a video file")

    try:
        video_format = mime_to_ext[video_mime]
    except KeyError as err:
        raise KeyError(f"Unsupported video format {video_mime=}") from err

    if video_format not in (v.value for v in VideoFormat):
        raise ValueError("Format is not allowed")

    return video_format
