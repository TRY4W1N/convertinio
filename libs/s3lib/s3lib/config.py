from pydantic import Field
from pydantic_settings import BaseSettings

from s3lib.const import MB5, MB20


class S3Config(BaseSettings):
    http_scheme: str = Field(alias="S3_SCHEME", default="http")
    host: str = Field(alias="S3_HOST", default="127.0.0.1")
    port: int = Field(alias="S3_PORT", default=9000)
    access_key: str = Field(alias="S3_ACCESS_KEY")
    secret_key: str = Field(alias="S3_SECRET_KEY")
    bucket: str = Field(alias="S3_BUCKET_NAME")
    region: str = Field(alias="S3_DEFAULT_REGION", default="us-east-1")
    file_default_ttl: int = Field(alias="S3_FILE_DEFAULT_TTL", default=3600)
    multipart_threshold_bytes: int = Field(
        alias="S3_MULTIPART_THRESHOLD_BYTES",
        default=MB20,
    )
    multipart_part_size_bytes: int = Field(
        alias="S3_MULTIPART_PART_SIZE_BYTES",
        default=MB5,
    )
    transfer_max_concurrency: int = Field(
        alias="S3_TRANSFER_MAX_CONCURRENCY",
        default=10,
    )
    transfer_use_threads: bool = Field(
        alias="S3_TRANSFER_USE_THREADS",
        default=True,
    )

    @property
    def connect_url(self) -> str:
        return f"{self.http_scheme}://{self.host}:{self.port}"

    @property
    def connect_endpoint(self) -> str:
        return f"{self.host}:{self.port}"

    @property
    def secure(self) -> bool:
        return True if self.http_scheme.lower() == "https" else False
