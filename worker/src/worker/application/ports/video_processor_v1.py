from typing import Protocol

from common.domain import enums

from worker.domain.dto.task_v1 import TaskParams


class VideoProcessorProtoV1(Protocol):
    def process(
        self, input: bytes, task: TaskParams, task_type: enums.TaskType
    ) -> bytes: ...
