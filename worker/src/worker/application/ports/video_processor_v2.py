import uuid
from typing import Protocol

from worker.domain.dto.task_v2 import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
)


class VideoProcessorProtoV2(Protocol):
    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> bytes: ...

    def process_compression(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskCompressionParamsDTO,
    ) -> bytes: ...

    def process_convertation(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskConvertationParamsDTO,
    ) -> bytes: ...
