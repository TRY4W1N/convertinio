from typing import Protocol

from common.application import dto


class TaskPublisherProto(Protocol):
    async def publish(self, message: dto.TaskTransferSchema) -> None: ...
