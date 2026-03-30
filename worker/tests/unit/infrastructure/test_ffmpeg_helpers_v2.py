import pytest
from common.domain.enums import VideoFormat

from worker.infrastructure.video_processor_v2.dto.video import (
    AudioStreamInfo,
    VideoInfo,
    VideoStreamInfo,
)
from worker.infrastructure.video_processor_v2.ffmpeg_helpers import (
    compare_target_with_current,
    get_video_info,
)


def test_compare_target_with_current_ignores_non_target_audio_fields() -> None:
    # Arrange
    current = VideoInfo(
        video_stream=VideoStreamInfo(
            width=1920,
            height=1080,
            pix_fmt="yuv420p",
            fps=30.0,
            sample_aspect_ratio="1:1",
            display_aspect_ratio="16:9",
        ),
        audio_stream=AudioStreamInfo(
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
            sample_fmt="fltp",
            bit_rate=192000,
        ),
    )
    target = VideoInfo(
        video_stream=VideoStreamInfo(
            width=1920,
            height=1080,
            pix_fmt="yuv420p",
            fps=30.0,
            sample_aspect_ratio="1:1",
            display_aspect_ratio="16:9",
        ),
        audio_stream=AudioStreamInfo(
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )

    # Act / Assert
    assert compare_target_with_current(current_params=current, target_params=target)


def test_get_video_info_parses_fps(monkeypatch: pytest.MonkeyPatch) -> None:
    # Arrange
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.ffmpeg_helpers.ffmpeg.probe",
        lambda _: {
            "format": {
                "duration": "5.0",
                "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
                "format_long_name": "QuickTime / MOV",
                "tags": {"major_brand": "isom"},
            },
            "streams": [
                {
                    "codec_type": "video",
                    "width": "1920",
                    "height": "1080",
                    "pix_fmt": "yuv420p",
                    "avg_frame_rate": "30000/1001",
                    "sample_aspect_ratio": "1:1",
                    "display_aspect_ratio": "16:9",
                }
            ],
        },
    )

    # Act
    result = get_video_info("video.mp4")

    # Assert
    assert result.video_format == VideoFormat.MP4
    assert result.video_stream is not None
    assert result.video_stream.fps == 30000 / 1001


def test_get_video_info_parses_audio_bitrate_to_int(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.ffmpeg_helpers.ffmpeg.probe",
        lambda _: {
            "format": {
                "duration": "5.0",
                "format_name": "mov,mp4,m4a,3gp,3g2,mj2",
                "format_long_name": "QuickTime / MOV",
                "tags": {"major_brand": "isom"},
            },
            "streams": [
                {
                    "codec_type": "video",
                    "width": "1920",
                    "height": "1080",
                    "pix_fmt": "yuv420p",
                    "avg_frame_rate": "30000/1001",
                },
                {
                    "codec_type": "audio",
                    "sample_rate": "48000",
                    "channels": "2",
                    "channel_layout": "stereo",
                    "sample_fmt": "fltp",
                    "bit_rate": "192000",
                },
            ],
        },
    )

    # Act
    result = get_video_info("video.mp4")

    # Assert
    assert result.audio_stream is not None
    assert result.audio_stream.bit_rate == 192000
