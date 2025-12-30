from typing import Protocol


class TelegramFileStorageProto(Protocol):
    async def download(self, file_id: str) -> bytes: ...
