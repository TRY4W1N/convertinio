import asyncpg
from dishka import AsyncContainer, make_async_container

from pglib.di_provider import PostgresProvider
from pglib.pool import PostgresConfig
from pglib.txmanager import TransactionManager
from pglib.txmanager.proto import TransactionManagerProto


def build_container() -> AsyncContainer:
    return make_async_container(PostgresProvider())


async def test_get_simple_depends() -> None:
    type_list = [
        PostgresConfig,
        asyncpg.Pool,
    ]
    container = build_container()
    for t in type_list:
        get_1 = await container.get(t)
        get_2 = await container.get(t)
        assert isinstance(get_1, t)
        assert isinstance(get_2, t)
        assert id(get_1) == id(get_2)


async def test_get_txmanager() -> None:
    container = build_container()
    pool_1 = await container.get(TransactionManagerProto)
    pool_2 = await container.get(TransactionManagerProto)
    assert isinstance(pool_1, TransactionManager)
    assert isinstance(pool_2, TransactionManager)
    assert id(pool_1) == id(pool_2)
