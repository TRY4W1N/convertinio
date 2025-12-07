import os
import uuid
from collections.abc import AsyncGenerator, Iterable
from pathlib import Path

import pytest
from asyncpg import Pool
from dishka import AsyncContainer, make_async_container
from pglib.di_provider import PostgresProvider
from pglib.txmanager.proto import TransactionManagerProto
from uuid_extensions import uuid7

from manager.application import ports
from manager.infrastructure.di_provider import InfrastructureProvider


def parse_migration(path: Path) -> tuple[Iterable[str], Iterable[str]]:
    with open(path) as f:  # noqa: ASYNC230
        content = f.read()
    parts = content.split("-- migrate:down\n")
    part = parts[1].replace("\n", "")
    down_migrations = [item for item in part.split(";") if item != ""]
    part = parts[0].replace("-- migrate:up\n", "").replace("\n", "")
    up_migrations = [item for item in part.split(";") if item != ""]
    return up_migrations, down_migrations


def parse_migrations(path: str | Path) -> tuple[Iterable[str], Iterable[str]]:
    migration_dir = Path(f"{path}/data/postgres")
    if not os.path.isdir(migration_dir):
        raise RuntimeError("Not found migrations!")
    ups: list[str] = []
    downs: list[str] = []
    for filename in os.listdir(migration_dir):
        filepath = migration_dir / Path(filename)
        up, down = parse_migration(filepath)
        ups.extend(up)
        downs.extend(down)
    downs.reverse()
    return ups, downs


@pytest.fixture()
async def container() -> AsyncGenerator[AsyncContainer]:  # noqa: ANN401
    container = make_async_container(
        PostgresProvider(),
        InfrastructureProvider(),
    )
    pool = await container.get(Pool)
    up_list, down_list = parse_migrations(path=os.getcwd())
    try:
        for migration in up_list:
            await pool.execute(migration)
        yield container
    finally:
        for migration in down_list:
            await pool.execute(migration)
        await container.close()


@pytest.fixture()
async def user_id(container: AsyncContainer) -> AsyncGenerator[uuid.UUID]:
    pool = await container.get(Pool)
    user_id: uuid.UUID = uuid7()
    async with pool.acquire() as conn:
        await conn.execute("INSERT INTO users(id) VALUES ($1)", user_id)
    yield user_id


@pytest.fixture()
async def tm(container: AsyncContainer) -> AsyncGenerator[TransactionManagerProto]:
    yield await container.get(TransactionManagerProto)


@pytest.fixture()
async def task_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.TaskRepositoryProto]:
    yield await container.get(ports.TaskRepositoryProto)
