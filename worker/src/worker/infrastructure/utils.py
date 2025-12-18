import magic

from worker.src.worker.domain.enum.task import VideoFormat
from worker.src.worker.infrastructure.const import mime_to_ext


def get_video_type(*, video_bytes: bytes) -> tuple[str, str]:
    if video_bytes is None:
        raise ValueError("Video is absent")
    mime = magic.from_buffer(buffer=video_bytes, mime=True)
    main, _, video_mime = mime.partition("/")

    if main != "video":
        raise ValueError("Not a video file")

    if mime_to_ext[video_mime]:
        video_format = mime_to_ext[video_mime]

    if video_format not in VideoFormat.__members__.values():
        raise ValueError("Format is not allowed")

    return main, video_format
