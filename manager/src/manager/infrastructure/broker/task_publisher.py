from common.application import dto
from rmqlib import RMQPublisher


class TaskPublisherRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def publish(self, message: dto.TaskTransferSchema) -> None:
        await self._publisher.publish(message=message.model_dump())
