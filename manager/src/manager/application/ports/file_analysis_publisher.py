from typing import Protocol

from common.application import schemas


class FileAnalysisPublisherProto(Protocol):
    async def publish(self, message: schemas.FileAnalysisProcessingSchema) -> None: ...
