import asyncpg

from pglib.pool.config import PostgresConfig


async def make_pool(config: PostgresConfig) -> asyncpg.Pool:
    return await asyncpg.create_pool(**config.model_dump())
