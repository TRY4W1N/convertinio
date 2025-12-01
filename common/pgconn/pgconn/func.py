import asyncpg  # type: ignore

from pgconn.config import PostgresConfig


def make_pool(config: PostgresConfig) -> asyncpg.pool:
    return asyncpg.create_pool(**config.model_dump())
