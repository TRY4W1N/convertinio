from typing import Protocol

from common.application import schemas


class TaskNotifierProto(Protocol):
    async def notify(self, message: schemas.TaskNotifyResult) -> None: ...
