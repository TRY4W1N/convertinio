import ffmpeg
import magic

from worker.src.const.const import allowed_video_formats



def transcode(*,src: str, destination: str, target: int):
    # Use to make video to the same params to join videos to one
    p = ffmpeg.probe(src)
    has_audio = any(s["codec_type"] == "audio" for s in p["streams"])
    video_filter = f"scale={target}:-2"
    if has_audio:
        ffmpeg.input(src).output(destination, vcodec="libx264", acodec="aac",
                                vf=video_filter, preset="medium", crf=23).overwrite_output().run(capture_stdout=True, capture_stderr=True)
    else:
        # if the video doesn't have audio, create silence audio
        duration = float(p["format"]["duration"])
        video = ffmpeg.input(src).video.filter("scale", target, -2)
        audio = ffmpeg.input('anullsrc=channel_layout=stereo:sample_rate=44100', f='lavfi') \
                .filter("atrim", end=duration).filter("asetpts", "PTS-STARTPTS")
        (
        ffmpeg
        .output(video, audio, destination, vcodec="libx264", acodec="aac", preset="medium", crf=23)
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True)
        )


def check_video_type(*, video_bytes: bytes) -> tuple[str, str]:
    if video_bytes is None:
        raise ValueError("Video is absent")
    mime = magic.from_buffer(buffer=video_bytes, mime=True)
    main, _, video_format = mime.partition("/")

    if main != "video":
        raise ValueError("Not a video file")

    if video_format not in allowed_video_formats:
        raise ValueError("Format is not allowed")

    return main, video_format

def format_srt_time(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"