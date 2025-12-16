from rmqlib import RMQPublisher

from worker.application import dto


class TaskNotifierRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def notify(self, message: dto.TaskNotifySchema) -> None:
        await self._publisher.publish(message=message.model_dump())
