import pytest

from s3lib import MinioClient, S3Config


@pytest.fixture(scope="session")
async def client_minio(config: S3Config) -> MinioClient:
    client = MinioClient(config=config)
    await client.create_bucket()
    return client
