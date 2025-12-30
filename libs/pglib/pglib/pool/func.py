import asyncpg
from asyncpg import (
    CannotConnectNowError,
    ConnectionDoesNotExistError,
    ConnectionFailureError,
    InvalidAuthorizationSpecificationError,
    InvalidCatalogNameError,
    InvalidPasswordError,
)

from pglib.pool.config import PostgresConfig
from pglib.pool.errors import PostgresConnectionError


async def make_pool(config: PostgresConfig) -> asyncpg.Pool:
    try:
        return await asyncpg.create_pool(**config.model_dump())
    except InvalidCatalogNameError as e:
        raise PostgresConnectionError(
            f"Database `{config.database}` does not exist on "
            f"{config.host}:{config.port}."
        ) from e
    except (InvalidPasswordError, InvalidAuthorizationSpecificationError) as e:
        raise PostgresConnectionError(
            "Authentication failed for user "
            f"`{config.user}` when connecting to "
            f"{config.host}:{config.port}/{config.database}."
        ) from e
    except (
        TimeoutError,
        OSError,
        ConnectionFailureError,
        CannotConnectNowError,
        ConnectionDoesNotExistError,
    ) as e:
        raise PostgresConnectionError(
            f"Could not connect to PostgreSQL at "
            f"{config.host}:{config.port}/{config.database}. "
            "Check host/port and network access."
        ) from e
