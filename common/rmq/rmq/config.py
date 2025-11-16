from typing import Any

from faststream.rabbit.utils import build_url
from pydantic import Field
from pydantic_settings import BaseSettings
from yarl import URL


class QueueArguments(BaseSettings):
    """Arguments for queues declaration."""

    x_message_ttl: int = Field(default=60 * 60 * 1000, alias="RMQ_TTL")

    @property
    def arguments(
        self,
    ) -> dict[str, Any]:
        """Arguments configuration for RMQ queue."""
        return {"x-message-ttl": self.x_message_ttl}


class RMQConfig(BaseSettings):
    """RabbitMQ configuration."""

    host: str = Field(alias="RMQ_HOST")
    port: int = Field(alias="RMQ_PORT", ge=0, lt=65536)
    user: str = Field(alias="RMQ_USERNAME")
    password: str = Field(alias="RMQ_PASS")

    graceful_timeout: int | float = Field(default=60, alias="RMQ_GRACEFUL_TIMEOUT")
    broker_reconnect_timeout: int = Field(default=5, alias="RMQ_RECONNECT_TIMEOUT")
    prefetch_count: int = Field(default=10, alias="RMQ_PREFETCH_COUNT")

    def get_connection_params(self) -> dict[str, Any]:
        params = {
            "login": self.user,
            "password": self.password,
            "host": self.host,
            "port": self.port,
        }

        return params

    @property
    def connection_url(self) -> URL:
        conn_params = self.get_connection_params()

        return build_url(
            login=conn_params.get("login"),
            password=conn_params.get("password"),
            host=conn_params.get("host"),
            port=conn_params.get("port"),
        )
