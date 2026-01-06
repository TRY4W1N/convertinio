from pydantic import Field
from pydantic_settings import BaseSettings


class ManagerClientConfig(BaseSettings):
    API_TOKEN: str = Field(alias="MANAGER_API_TOKEN")
    API_BASE_URL: str = Field(alias="MANAGER_API_BASE_URL")
    API_BASE_PATH: str = Field(alias="MANAGER_API_BASE_PATH", default="/api")
    API_TIMEOUT_SECONDS: float = Field(
        alias="MANAGER_API_TIMEOUT_SECONDS",
        default=120.0,
    )
