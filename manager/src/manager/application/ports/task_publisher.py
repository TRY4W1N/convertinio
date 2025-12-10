from typing import Protocol

from manager.application import dto


# TODO JUST FOR TEST
class TaskPublisherProto(Protocol):
    async def publish(self, message: dto.TaskTransferDTO) -> None: ...
