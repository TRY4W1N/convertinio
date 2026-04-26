from common.application import schemas
from rmqlib import RMQPublisher


class FileAnalysisNotifierRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def notify(self, message: schemas.FileAnalysisNotifySchema) -> None:
        await self._publisher.publish(message=message.model_dump(mode="json"))
