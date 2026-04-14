import uuid
from typing import Protocol

from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
)

from worker.domain.dto.task_v2 import VideoProcessingResultDTO


class VideoProcessorProtoV2(Protocol):
    def process_subtitling(
        self,
        task_id: uuid.UUID,
        video: bytes,
        srt: bytes,
        params: TaskSubtitlingParamsDTO,
    ) -> VideoProcessingResultDTO: ...

    def process_compression(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskCompressionParamsDTO,
    ) -> VideoProcessingResultDTO: ...

    def process_convertation(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskConvertationParamsDTO,
    ) -> VideoProcessingResultDTO: ...

    def process_join(
        self,
        task_id: uuid.UUID,
        main_video_bytes: bytes,
        join_video_bytes: bytes,
    ) -> VideoProcessingResultDTO: ...

    def process_cutting(
        self,
        task_id: uuid.UUID,
        video: bytes,
        params: TaskVideoCuttingParamsDTO,
    ) -> VideoProcessingResultDTO: ...
