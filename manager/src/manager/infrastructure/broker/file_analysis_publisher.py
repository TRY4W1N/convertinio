from common.application import schemas
from rmqlib import RMQPublisher

from manager.application import errors


class FileAnalysisPublisherRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def publish(self, message: schemas.FileAnalysisProcessingSchema) -> None:
        try:
            await self._publisher.publish(message=message.model_dump())
        except Exception as e:
            raise errors.TaskPublisherError(
                "File analysis publish to broker failed"
            ) from e
