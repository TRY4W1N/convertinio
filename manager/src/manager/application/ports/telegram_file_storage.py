from typing import Protocol


class TelegramFileStorageProto(Protocol):
    async def download(self, file_id: str) -> bytes: ...

    async def upload(
        self,
        chat_id: int,
        filename: str,
        content: bytes,
        message: str | None = None,
    ) -> str: ...
