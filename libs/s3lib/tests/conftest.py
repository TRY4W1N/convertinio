import pytest

from s3lib import S3Config


@pytest.fixture(scope="session")
def config() -> S3Config:
    return S3Config()
