from typing import Protocol

from worker.application import dto


class TaskNotifierProto(Protocol):
    async def notify(self, message: dto.TaskNotifySchema) -> None: ...
