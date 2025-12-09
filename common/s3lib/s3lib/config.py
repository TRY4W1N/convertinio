from pydantic import Field
from pydantic_settings import BaseSettings


class S3Config(BaseSettings):
    http_scheme: str = Field(alias="S3_SCHEME", default="http")
    host: str = Field(alias="S3_HOST", default="127.0.0.1")
    port: int = Field(alias="S3_PORT", default=9000)
    access_key: str = Field(alias="S3_ACCESS_KEY")
    secret_key: str = Field(alias="S3_SECRET_KEY")
    bucket: str = Field(alias="S3_BUCKET_NAME")
    region: str = Field(alias="S3_DEFAULT_REGION", default="us-east-1")
    url_default_ttl: int = Field(alias="S3_URL_DEFAULT_TTL", default=3600)
    file_default_ttl: int = Field(alias="S3_FILE_DEFAULT_TTL", default=3600)

    @property
    def connect_url(self) -> str:
        return f"{self.http_scheme}://{self.host}:{self.port}"

    @property
    def connect_endpoint(self) -> str:
        return f"{self.host}:{self.port}"

    @property
    def secure(self) -> bool:
        return True if self.http_scheme.lower() == "https" else False
