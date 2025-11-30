import asyncio

from minio.client import MinioClient


async def test_upload_file(client: MinioClient) -> None:
    # Arrange
    name = "file.txt"
    content = b"hello world"

    # Act
    await client.upload(name=name, content=content)

    # Assert
    downloaded = await client.download(name)
    assert downloaded == content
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
