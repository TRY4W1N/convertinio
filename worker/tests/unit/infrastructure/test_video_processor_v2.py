from unittest.mock import MagicMock, mock_open

import pytest
from common.domain.dto import TaskVideoCuttingParamsDTO
from common.domain.enums import VideoFormat

from worker.domain.dto.task_v2 import VideoProcessingResultDTO
from worker.infrastructure.video_processor_v2.processor import VideoProcessorFFmpegV2


def test_process_join_cleans_tmpdir_on_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    join_processor = MagicMock()
    join_processor.prepare_videos_for_concat.return_value = (
        "/tmp/worker-join/main_input",
        "/tmp/worker-join/join_input",
    )
    join_processor.concat.return_value = "/tmp/worker-join/output.mp4"
    processor = VideoProcessorFFmpegV2(join_processor=join_processor)

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.tempfile.mkdtemp",
        MagicMock(return_value="/tmp/worker-join"),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_info",
        MagicMock(),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_type",
        MagicMock(return_value=VideoFormat.MP4),
    )
    monkeypatch.setattr(
        "builtins.open",
        mock_open(read_data=b"joined"),
    )
    rmtree_mock = MagicMock()
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.shutil.rmtree",
        rmtree_mock,
    )

    # Act
    result = processor.process_join(
        task_id=MagicMock(),
        main_video_bytes=b"main",
        join_video_bytes=b"join",
    )

    # Assert
    assert result == VideoProcessingResultDTO(content=b"joined", fmt=VideoFormat.MP4)
    rmtree_mock.assert_called_once_with("/tmp/worker-join")


def test_process_join_cleans_tmpdir_on_concat_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    join_processor = MagicMock()
    join_processor.prepare_videos_for_concat.return_value = (
        "/tmp/worker-join/main_input",
        "/tmp/worker-join/join_input",
    )
    join_processor.concat.side_effect = RuntimeError("boom")
    processor = VideoProcessorFFmpegV2(join_processor=join_processor)

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.tempfile.mkdtemp",
        MagicMock(return_value="/tmp/worker-join"),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_info",
        MagicMock(),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_type",
        MagicMock(return_value=VideoFormat.MP4),
    )
    monkeypatch.setattr(
        "builtins.open",
        mock_open(),
    )
    rmtree_mock = MagicMock()
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.shutil.rmtree",
        rmtree_mock,
    )

    # Act / Assert
    try:
        processor.process_join(
            task_id=MagicMock(),
            main_video_bytes=b"main",
            join_video_bytes=b"join",
        )
    except ValueError as exc:
        assert "Join video execute error" in str(exc)
    else:
        raise AssertionError("process_join must raise ValueError on concat error")

    rmtree_mock.assert_called_once_with("/tmp/worker-join")


def test_process_join_preserves_processing_error_when_cleanup_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    join_processor = MagicMock()
    join_processor.prepare_videos_for_concat.return_value = (
        "/tmp/worker-join/main_input",
        "/tmp/worker-join/join_input",
    )
    join_processor.concat.side_effect = RuntimeError("boom")
    processor = VideoProcessorFFmpegV2(join_processor=join_processor)

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.tempfile.mkdtemp",
        MagicMock(return_value="/tmp/worker-join"),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_info",
        MagicMock(),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_type",
        MagicMock(return_value=VideoFormat.MP4),
    )
    monkeypatch.setattr(
        "builtins.open",
        mock_open(),
    )
    rmtree_mock = MagicMock(side_effect=OSError("cleanup"))
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.shutil.rmtree",
        rmtree_mock,
    )

    # Act / Assert
    try:
        processor.process_join(
            task_id=MagicMock(),
            main_video_bytes=b"main",
            join_video_bytes=b"join",
        )
    except ValueError as exc:
        assert "Join video execute error" in str(exc)
        assert "boom" in str(exc)
    else:
        raise AssertionError(
            "process_join must keep processing error on cleanup failure"
        )

    rmtree_mock.assert_called_once_with("/tmp/worker-join")


def test_process_cutting_cleans_tmpdir_on_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Arrange
    join_processor = MagicMock()
    processor = VideoProcessorFFmpegV2(join_processor=join_processor)
    input_info = MagicMock()
    input_info.video_stream = MagicMock(codec="h264")
    input_info.audio_stream = MagicMock(codec="aac")

    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.tempfile.mkdtemp",
        MagicMock(return_value="/tmp/worker-cut"),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_info",
        MagicMock(return_value=input_info),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.get_video_type",
        MagicMock(return_value=VideoFormat.MP4),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.run_ffmpeg",
        MagicMock(),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.ffmpeg.input",
        MagicMock(return_value=MagicMock(video=MagicMock(), audio=MagicMock())),
    )
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.ffmpeg.output",
        MagicMock(
            return_value=MagicMock(overwrite_output=MagicMock(return_value=MagicMock()))
        ),
    )
    monkeypatch.setattr("builtins.open", mock_open(read_data=b"cut"))
    rmtree_mock = MagicMock()
    monkeypatch.setattr(
        "worker.infrastructure.video_processor_v2.processor.shutil.rmtree",
        rmtree_mock,
    )

    # Act
    result = processor.process_cutting(
        task_id=MagicMock(),
        video=b"video",
        params=TaskVideoCuttingParamsDTO(start_seconds=1.0, end_seconds=3.0),
    )

    # Assert
    assert result == VideoProcessingResultDTO(content=b"cut", fmt=VideoFormat.MP4)
    rmtree_mock.assert_called_once_with("/tmp/worker-cut")
