import magic

from src.const.const import allowed_video_formats


def check_video_type(func):
    def wrapper(*args, **kwargs):
        vb = kwargs.get("video_bytes")
        if vb is None:
            raise ValueError("Video is absent")
        
        mime = magic.from_buffer(vb, mime=True)
        main, _, video_format = mime.partition("/")

        if main != "video":
            raise ValueError("Not a video file")

        if video_format not in allowed_video_formats:
            raise ValueError("Format is not allowed")

        res = func(*args, **kwargs)
        return res
    return wrapper

