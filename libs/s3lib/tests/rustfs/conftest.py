from collections.abc import AsyncIterable

import pytest

from s3lib.config import S3Config
from s3lib.rustfs.client import RustFSClient


@pytest.fixture
async def client_rustfs(config: S3Config) -> AsyncIterable[RustFSClient]:
    client = RustFSClient(config=config)
    await client.create_bucket()
    try:
        yield client
    finally:
        await client.close()
