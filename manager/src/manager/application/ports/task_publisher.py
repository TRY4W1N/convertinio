from typing import Protocol

from manager.application import dto


class TaskPublisherProto(Protocol):
    async def publish(self, message: dto.TaskTransferDTO) -> None: ...
