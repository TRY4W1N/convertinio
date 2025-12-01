from collections.abc import AsyncGenerator

import asyncpg
import pytest

from pglib.pool import PostgresConfig, make_pool
from pglib.txmanager import TransactionManager


@pytest.fixture
async def pool() -> AsyncGenerator[None, asyncpg.Pool]:
    config = PostgresConfig()
    pool = await make_pool(config=config)
    try:
        yield pool
    finally:
        await pool.close()


@pytest.fixture
async def txmanager(pool: asyncpg.Pool) -> AsyncGenerator[None, TransactionManager]:
    return TransactionManager(pool=pool)
