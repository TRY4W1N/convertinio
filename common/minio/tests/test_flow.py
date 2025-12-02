import asyncio
import os

from minio import FileAsyncIterable, MinioClient
from minio.const import MB5


class FileStub:
    def __init__(self, size: int) -> None:
        self.content = os.urandom(size)

    async def read(self, size: int) -> bytes:
        chunk = self.content[:size]
        self.content = self.content[size:]
        return chunk


async def test_upload_bytes_file(client: MinioClient) -> None:
    # Arrange
    name = "file.txt"
    content = b"hello world"

    # Act
    await client.upload(name=name, content=content)

    # Assert
    downloaded = await client.download(name)
    assert downloaded == content
    await client.delete(name=name)


async def test_upload_file_async_iterable(client: MinioClient) -> None:
    # Arrange
    name = "file_async.bin"
    file = FileStub(size=MB5)
    start_content = file.content
    content = FileAsyncIterable(file=file)

    # Act
    await client.upload(name=name, content=content)

    # Assert
    downloaded = await client.download(name)
    assert downloaded == start_content
    await client.delete(name=name)


async def test_upload_with_ttl_and_expiration(client: MinioClient) -> None:
    # Arrange
    name = "file2.txt"
    content = b"ttl test"

    # Act
    await client.upload(name=name, content=content, ttl_seconds=1)

    # Assert
    assert await client.is_expired(name=name) is False
    await asyncio.sleep(2)
    assert await client.is_expired(name=name) is True
    await client.delete(name=name)
