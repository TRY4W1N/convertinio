import asyncio
import os

from s3lib import FileAsyncIterable
from s3lib.const import MB5
from s3lib.minio.client import MinioClient


class FileStub:
    def __init__(self, size: int) -> None:
        self.content = os.urandom(size)

    async def read(self, size: int) -> bytes:
        chunk = self.content[:size]
        self.content = self.content[size:]
        return chunk


async def test_upload_bytes_file(client_minio: MinioClient) -> None:
    # Arrange
    name = "file.txt"
    content = b"hello world"

    # Act
    await client_minio.upload(path=name, content=content)

    # Assert
    downloaded = await client_minio.download(name)
    assert downloaded == content
    await client_minio.delete(name)


async def test_download_stream_returns_metadata_and_content(
    client_minio: MinioClient,
) -> None:
    # Arrange
    name = "streamed.txt"
    content = b"stream me"

    # Act
    await client_minio.upload(path=name, content=content, content_type="text/plain")
    stream = await client_minio.download_stream(path=name, chunk_size=2)

    # Assert
    try:
        assert stream.content_type == "text/plain"
        assert stream.content_length == len(content)
        result = b"".join([chunk async for chunk in stream])
        assert result == content
    finally:
        await stream.close()
        await client_minio.delete(name)


async def test_download_stream_close_is_idempotent(
    client_minio: MinioClient,
) -> None:
    # Arrange
    name = "streamed-close.txt"
    content = b"close me please"

    # Act
    await client_minio.upload(path=name, content=content)
    stream = await client_minio.download_stream(path=name, chunk_size=4)

    # Assert
    try:
        first_chunk = await stream.__anext__()
        assert first_chunk == content[:4]
    finally:
        await stream.close()
        await stream.close()
        await client_minio.delete(name)


async def test_upload_file_async_iterable(client_minio: MinioClient) -> None:
    # Arrange
    name = "file_async.bin"
    file = FileStub(size=MB5 * 2)
    start_content = file.content
    content = FileAsyncIterable(file=file)

    # Act
    await client_minio.upload(path=name, content=content)

    # Assert
    downloaded = await client_minio.download(name)
    assert downloaded == start_content
    await client_minio.delete(name)


async def test_upload_with_ttl_and_expiration(client_minio: MinioClient) -> None:
    # Arrange
    name = "file2.txt"
    content = b"ttl test"

    # Act
    await client_minio.upload(path=name, content=content, ttl_seconds=1)

    # Assert
    assert await client_minio.is_expired(path=name) is False
    await asyncio.sleep(2)
    assert await client_minio.is_expired(path=name) is True
    await client_minio.delete(name)


async def test_upload_with_metadata_and_get_metadata(
    client_minio: MinioClient,
) -> None:
    # Arrange
    name = "file_meta.txt"
    content = b"meta test"
    metadata = {"source": "tests", "attempt": 1}

    # Act
    await client_minio.upload(path=name, content=content, metadata=metadata)

    # Assert
    result = await client_minio.get_metadata(name)
    assert result["source"] == "tests"
    assert result["attempt"] == "1"
    assert "expires_at" in result
    await client_minio.delete(name)
