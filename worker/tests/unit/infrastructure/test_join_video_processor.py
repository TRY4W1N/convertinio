from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from common.domain.enums import VideoFormat

from worker.infrastructure.video_processor_v2.dto.video import (
    AudioStreamInfo,
    VideoInfo,
    VideoStreamInfo,
)
from worker.infrastructure.video_processor_v2.join_video_processor import (
    JoinOperationProcessor,
)


class DummyStream:
    def __init__(self) -> None:
        self.filters: list[tuple[str, tuple[object, ...], dict[str, object]]] = []

    def filter(self, name: str, *args: object, **kwargs: object) -> "DummyStream":
        self.filters.append((name, args, kwargs))
        return self


def test_prepare_videos_for_concat_uses_format_value_in_temp_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    processor = JoinOperationProcessor(blur_strength=40)
    current_info = VideoInfo(
        video_format=VideoFormat.MP4,
        video_stream=VideoStreamInfo(width=1920, height=1080, pix_fmt="yuv420p"),
        audio_stream=AudioStreamInfo(
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )
    target_info = VideoInfo(
        video_format=VideoFormat.MP4,
        video_stream=VideoStreamInfo(width=1280, height=720, pix_fmt="yuv420p"),
        audio_stream=AudioStreamInfo(
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
        ),
    )
    get_video_info_mock = MagicMock(side_effect=[current_info, current_info])
    compare_mock = MagicMock(side_effect=[False, False])
    transcode_mock = MagicMock(
        side_effect=["/tmp/job/new_main_input.mp4", "/tmp/job/new_join_input.mp4"]
    )

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.get_video_info",
        get_video_info_mock,
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.get_video_type",
        MagicMock(return_value=VideoFormat.MP4),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor._build_target_from_two",
        MagicMock(return_value=target_info),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.compare_target_with_current",
        compare_mock,
    )
    monkeypatch.setattr(processor, "_transcode", transcode_mock)

    # Act
    result = processor.prepare_videos_for_concat(
        main_video_path="/tmp/job/main.mp4",
        join_video_path="/tmp/job/join.mp4",
        tmpdir="/tmp/job",
    )

    # Assert
    assert result == ("/tmp/job/new_main_input.mp4", "/tmp/job/new_join_input.mp4")
    assert (
        transcode_mock.call_args_list[0].kwargs["output_path"]
        == "/tmp/job/new_main_input.mp4"
    )
    assert (
        transcode_mock.call_args_list[1].kwargs["output_path"]
        == "/tmp/job/new_join_input.mp4"
    )


def test_concat_normalizes_audio_before_concat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    processor = JoinOperationProcessor(blur_strength=40)
    main_input = SimpleNamespace(video=DummyStream(), audio=DummyStream())
    join_input = SimpleNamespace(video=DummyStream(), audio=DummyStream())
    output_stmt = MagicMock()
    output_stmt.overwrite_output.return_value = output_stmt
    ffmpeg_filter_mock = MagicMock(return_value="concat-node")
    ffmpeg_output_mock = MagicMock(return_value=output_stmt)
    run_ffmpeg_mock = MagicMock()

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.ffmpeg.input",
        MagicMock(side_effect=[main_input, join_input]),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.ffmpeg.filter",
        ffmpeg_filter_mock,
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.ffmpeg.output",
        ffmpeg_output_mock,
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.join_video_processor.run_ffmpeg",
        run_ffmpeg_mock,
    )

    main_info = VideoInfo(
        video_stream=VideoStreamInfo(
            width=1920,
            height=1080,
            pix_fmt="yuv420p",
            fps=25.0,
        ),
        audio_stream=AudioStreamInfo(
            sample_rate=44100,
            channels=1,
            channel_layout="mono",
            sample_fmt="s16",
        ),
    )
    join_info = VideoInfo(
        video_stream=VideoStreamInfo(
            width=1920,
            height=1080,
            pix_fmt="yuv420p",
            fps=30.0,
        ),
        audio_stream=AudioStreamInfo(
            sample_rate=48000,
            channels=2,
            channel_layout="stereo",
            sample_fmt="fltp",
        ),
    )

    # Act
    result = processor.concat(
        main_file_path="/tmp/main.mp4",
        main_file_info=main_info,
        join_video_path="/tmp/join.mp4",
        join_video_info=join_info,
        output="/tmp/output.mp4",
    )

    # Assert
    assert result == "/tmp/output.mp4"
    assert (
        "aformat",
        (),
        {"sample_fmts": "fltp", "sample_rates": 48000, "channel_layouts": "stereo"},
    ) in main_input.audio.filters
    assert (
        "aformat",
        (),
        {"sample_fmts": "fltp", "sample_rates": 48000, "channel_layouts": "stereo"},
    ) in join_input.audio.filters
    run_ffmpeg_mock.assert_called_once_with(stmt=output_stmt)
