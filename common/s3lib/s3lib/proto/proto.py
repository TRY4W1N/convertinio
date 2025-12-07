import uuid
from typing import Protocol, Self


class FileProto(Protocol):
    async def read(self, size: int) -> bytes: ...


class FileStream(Protocol):
    def __aiter__(self) -> Self: ...

    async def __anext__(self) -> bytes: ...


class S3StorageProto(Protocol):
    async def upload(
        self,
        path: str | uuid.UUID,
        content: bytes | FileStream,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        """Upload file"""
        ...

    async def delete(self, path: str) -> None:
        """Delete file"""
        ...
