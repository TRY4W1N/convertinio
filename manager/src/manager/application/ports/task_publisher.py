from typing import Protocol

from common.application import schemas


class TaskPublisherProto(Protocol):
    async def publish(self, message: schemas.TaskProcessingSchema) -> None: ...
