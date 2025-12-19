from typing import Protocol

from common.domain import enums

from worker.domain.dto.task import TaskParams


class VideoProcessorProto(Protocol):
    def process(
        self, input: bytes, task: TaskParams, task_type: enums.TaskType
    ) -> bytes: ...
