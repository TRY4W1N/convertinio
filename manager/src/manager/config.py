from pydantic import Field
from pydantic_settings import BaseSettings


class ApplicationConfig(BaseSettings):
    SERVICE_NAME: str = Field(alias="SERVICE_NAME")
    SERVICE_VERSION: str = Field(alias="SERVICE_VERSION")
