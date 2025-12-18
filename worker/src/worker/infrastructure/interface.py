from typing import Protocol

from worker.src.worker.domain.dto.task import TaskDTO
from worker.src.worker.domain.enum.task import TaskType


class VideoProcess(Protocol):
    def process(self, input: bytes, task: TaskDTO, task_type: TaskType) -> bytes: ...
