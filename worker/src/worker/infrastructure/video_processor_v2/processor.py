import logging
import uuid

from structlog import get_logger

from worker.domain.dto.task_v2 import TaskSubtitlingParamsDTO

logger: logging.Logger = get_logger()


class VideoProcessorFFmpegV2:
    def __init__(self) -> None: ...

    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> bytes:
        return b""
