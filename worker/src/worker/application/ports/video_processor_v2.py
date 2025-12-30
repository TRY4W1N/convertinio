import uuid
from typing import Protocol

from worker.domain.dto.task_v2 import TaskSubtitlingParamsDTO


class VideoProcessorProtoV2(Protocol):
    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> bytes: ...
