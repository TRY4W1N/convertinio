import uuid
from typing import Protocol, Self


class FileProto(Protocol):
    async def read(self, size: int) -> bytes: ...


class FileStream(Protocol):
    @property
    def chunk_size(self) -> int: ...

    def __aiter__(self) -> Self: ...

    async def __anext__(self) -> bytes: ...


class S3StorageProto(Protocol):
    async def create_bucket(self) -> None:
        """Create bucket if not exist"""
        ...

    async def upload(
        self,
        path: str | uuid.UUID,
        content: bytes | FileStream,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
    ) -> None:
        """Upload file"""
        ...

    async def download(self, path: str) -> bytes:
        """Download file"""

    async def delete(self, *paths: str) -> None:
        """Delete files"""
        ...

    async def is_expired(self, path: str) -> bool:
        """Check file ttl"""
        ...
