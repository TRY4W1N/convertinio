from collections.abc import AsyncIterable

import pytest

from s3lib.config import S3Config
from s3lib.minio.client import MinioClient


@pytest.fixture
async def client_minio(config: S3Config) -> AsyncIterable[MinioClient]:
    client = MinioClient(config=config)
    await client.create_bucket()
    try:
        yield client
    finally:
        await client.close()
