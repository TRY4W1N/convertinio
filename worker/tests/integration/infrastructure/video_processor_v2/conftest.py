import pytest

from worker.infrastructure.video_processor_v2.processor import VideoProcessorFFmpegV2


@pytest.fixture
def video_processor() -> VideoProcessorFFmpegV2:
    return VideoProcessorFFmpegV2()
