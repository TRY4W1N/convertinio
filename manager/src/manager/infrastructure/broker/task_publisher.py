from dataclasses import asdict

from rmqlib import RMQPublisher

from manager.application import dto


class TaskPublisherRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def publish(self, message: dto.TaskTransferDTO) -> None:
        await self._publisher.publish(asdict(message))
