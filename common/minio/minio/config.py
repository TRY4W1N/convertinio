from pydantic import Field
from pydantic_settings import BaseSettings


class MinioConfig(BaseSettings):
    http_scheme: str = Field(alias="MINIO_SCHEME", default="http")
    host: str = Field(alias="MINIO_HOST", default="127.0.0.1")
    port: int = Field(alias="MINIO_PORT", default=9000)
    access_key: str = Field(alias="MINIO_ACCESS_KEY")
    secret_key: str = Field(alias="MINIO_SECRET_KEY")
    bucket: str = Field(alias="MINIO_BUCKET_NAME")
    region: str = Field(alias="MINIO_DEFAULT_REGION", default="us-east-1")
    url_default_ttl: int = Field(alias="MINIO_URL_DEFAULT_TTL", default=3600)
    file_default_ttl: int = Field(alias="MINIO_FILE_DEFAULT_TTL", default=3600)

    @property
    def endpoint(self) -> str:
        return f"{self.http_scheme}://{self.host}:{self.port}"
