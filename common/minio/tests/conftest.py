import pytest

from minio import MinioClient, MinioConfig


@pytest.fixture(scope="session")
def config() -> MinioConfig:
    return MinioConfig()


@pytest.fixture(scope="session")
async def client(config: MinioConfig) -> MinioClient:
    client = MinioClient(config=config)
    await client.create_bucket()
    return client
