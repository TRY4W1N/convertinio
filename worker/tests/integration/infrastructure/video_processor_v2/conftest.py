import pytest

from worker.infrastructure.video_processor_v2.join_video_processor import (
    JoinOperationProcessor,
)
from worker.infrastructure.video_processor_v2.processor import VideoProcessorFFmpegV2
from common.domain.const.task_params import DEFAULT_BLUR_STRENGTH


@pytest.fixture
def video_processor() -> VideoProcessorFFmpegV2:
    join_processor = JoinOperationProcessor(blur_strength=DEFAULT_BLUR_STRENGTH)
    return VideoProcessorFFmpegV2(video_processor=join_processor)
