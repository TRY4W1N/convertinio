import pytest

from pglib.pool import PostgresConfig, PostgresConnectionError, make_pool


async def test_ok() -> None:
    config = PostgresConfig()
    pool = await make_pool(config=config)
    async with pool.acquire() as conn:
        value = await conn.fetchval("SELECT 1")
    assert value == 1
    await pool.close()


async def test_unknown_host() -> None:
    config = PostgresConfig()
    config.host = "13.13.13.13"
    config.timeout = 1
    with pytest.raises(PostgresConnectionError, match="Could not connect"):
        await make_pool(config=config)


async def test_unknown_database() -> None:
    config = PostgresConfig()
    config.database = "bibka"
    with pytest.raises(PostgresConnectionError, match="does not exist"):
        await make_pool(config=config)


async def test_invalid_creds() -> None:
    config = PostgresConfig()
    config.user = "bibka"
    config.password = "bobka"
    with pytest.raises(PostgresConnectionError, match="Authentication failed"):
        await make_pool(config=config)
