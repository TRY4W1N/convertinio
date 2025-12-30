from pydantic import Field
from pydantic_settings import BaseSettings


class ApplicationConfig(BaseSettings):
    SERVICE_NAME: str = Field(alias="SERVICE_NAME", default="tgbot")
    SERVICE_VERSION: str = Field(alias="SERVICE_VERSION", default="0.0.0")
    BOT_TOKEN: str = Field(alias="BOT_TOKEN")
