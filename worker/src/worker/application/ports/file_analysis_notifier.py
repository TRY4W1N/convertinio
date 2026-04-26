from typing import Protocol

from common.application import schemas


class FileAnalysisNotifierProto(Protocol):
    async def notify(self, message: schemas.FileAnalysisNotifySchema) -> None: ...
