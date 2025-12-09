from datetime import timedelta
from typing import Any

from faststream.rabbit.utils import build_url
from pydantic import Field
from pydantic_settings import BaseSettings
from yarl import URL


def queue_ttl(seconds: int = 0, minutes: int = 0, hours: int = 0) -> dict[str, int]:
    """Queue ttl"""
    _values = [seconds, minutes, hours]
    if not any(_values):
        raise ValueError("Set one of value for TTL: seconds, minutes, hours")
    if sum(_values) <= 0:
        raise ValueError("Set positive values for TTL")
    value = timedelta(seconds=0)
    if seconds is not None:
        value += timedelta(seconds=seconds)
    if minutes is not None:
        value += timedelta(minutes=minutes)
    if hours is not None:
        value += timedelta(hours=hours)
    total = int(value.total_seconds())
    if total == 0:
        raise NotImplementedError("Value for queue can't be set")
    return {"x-message-ttl": total * 1000}


class RMQConfig(BaseSettings):
    host: str = Field(alias="RMQ_HOST", default="127.0.0.1")
    port: int = Field(alias="RMQ_PORT", default=5672)
    user: str = Field(alias="RMQ_USERNAME")
    password: str = Field(alias="RMQ_PASS")

    graceful_timeout: int | float = Field(default=60, alias="RMQ_GRACEFUL_TIMEOUT")
    reconnect_timeout: int = Field(default=5, alias="RMQ_RECONNECT_TIMEOUT")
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

    @property
    def connection_url_hidden(self) -> str:
        return f"http://***:***@{self.host}:{self.port}"
