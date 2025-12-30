from pydantic import Field
from pydantic_settings import BaseSettings


class TelegramConfig(BaseSettings):
    BOT_TOKEN: str = Field(alias="BOT_TOKEN")
    TIMEOUT_SECONDS: float = Field(alias="TELEGRAM_TIMEOUT_SECONDS", default=30.0)
