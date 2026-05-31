import os

import pytest

from s3lib import S3Config


@pytest.fixture(scope="session")
def config() -> S3Config:
    return S3Config(
        S3_SCHEME=os.getenv("S3_SCHEME", "http"),
        S3_HOST=os.getenv("S3_HOST", "127.0.0.1"),
        S3_PORT=int(os.getenv("S3_PORT", "9000")),
        S3_ACCESS_KEY=os.getenv("S3_ACCESS_KEY", "defaultUser"),
        S3_SECRET_KEY=os.getenv("S3_SECRET_KEY", "defaultPassword"),
        S3_DEFAULT_REGION=os.getenv("S3_DEFAULT_REGION", "us-east-1"),
        S3_BUCKET_NAME=os.getenv("S3_BUCKET_NAME", "convertinio"),
    )
