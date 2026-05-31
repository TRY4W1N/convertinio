import io
import uuid
from collections.abc import Mapping
from os import PathLike
from typing import Any, Protocol, Self

from s3lib.const import MB5


class FileProto(Protocol):
    async def read(self, size: int) -> bytes: ...


class FileStream(Protocol):
    @property
    def chunk_size(self) -> int: ...

    def __aiter__(self) -> Self: ...

    async def __anext__(self) -> bytes: ...


class FileDownloadStreamProto(Protocol):
    @property
    def content_type(self) -> str | None: ...

    @property
    def content_length(self) -> int | None: ...

    def __aiter__(self) -> Self: ...

    async def __anext__(self) -> bytes: ...

    async def close(self) -> None: ...


class S3StorageProto(Protocol):
    async def create_bucket(self) -> None:
        """Create bucket if not exist"""
        ...

    async def upload(
        self,
        path: str | uuid.UUID,
        content: bytes | io.BytesIO | FileStream,
        content_type: str | None = None,
        ttl_seconds: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Upload file"""
        ...

    async def upload_file(
        self,
        path: str | uuid.UUID,
        file_path: str | PathLike[str],
        content_type: str | None = None,
        ttl_seconds: int | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> None:
        """Upload local file"""
        ...

    async def download(self, path: str) -> bytes:
        """Download file"""

    async def download_to_file(
        self,
        path: str,
        file_path: str | PathLike[str],
    ) -> None:
        """Download file to local path"""
        ...

    async def download_stream(
        self,
        path: str,
        chunk_size: int = MB5,
    ) -> FileDownloadStreamProto:
        """Download file as async stream"""

    async def delete(self, *paths: str) -> None:
        """Delete files"""
        ...

    async def get_metadata(self, path: str) -> dict[str, str]:
        """Get file metadata"""
        ...

    async def close(self) -> None:
        """Close client session"""
        ...
