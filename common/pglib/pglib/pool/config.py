from pydantic import Field
from pydantic_settings import BaseSettings


class PostgresConfig(BaseSettings):
    database: str = Field(alias="PG_DATABASE")
    user: str = Field(alias="PG_USER", default="postgres")
    password: str = Field(alias="PG_PASS", default="postgres")
    host: str = Field(alias="PG_HOST", default="127.0.0.1")
    port: int = Field(alias="PG_PORT", default=5432)

    min_size: int = Field(alias="PG_POOL_MIN_SIZE", default=1)
    max_size: int = Field(alias="PG_POOL_MAX_SIZE", default=10)
    timeout: int = Field(alias="PG_POOL_TIMEOUT", default=10)
