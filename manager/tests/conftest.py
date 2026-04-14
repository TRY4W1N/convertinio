import os
import re
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

import pytest
from asyncpg import Pool
from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider
from pglib.di_provider import PostgresProvider
from pglib.pool import PostgresConfig, make_pool
from pglib.txmanager.proto import TransactionManagerProto
from uuid_extensions import uuid7

from manager.application import ports
from manager.application.usecases.di_provider import UsecaseProvider
from manager.domain import types
from manager.infrastructure.di_provider import InfrastructureProvider


def parse_migration(path: Path) -> tuple[list[str], list[str]]:
    with open(path) as f:  # noqa: ASYNC230
        content = f.read()
    parts = content.split("-- migrate:down\n")
    part = parts[1].replace("\n", " ")
    down_migrations = [item.strip() for item in part.split(";") if item.strip() != ""]
    part = parts[0].replace("-- migrate:up\n", "").replace("\n", " ")
    up_migrations = [item.strip() for item in part.split(";") if item.strip() != ""]
    return up_migrations, down_migrations


def migration_sort_key(filename: str) -> int:
    match = re.search(r"^(\d{14})", filename)
    return int(match.group(1)) if match else 0


def parse_migrations(
    path: str | Path,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    migration_dir = Path(f"{path}/data/postgres")
    if not os.path.isdir(migration_dir):
        raise RuntimeError("Not found migrations!")
    ups: list[tuple[str, str]] = []
    downs: list[tuple[str, str]] = []
    for filename in sorted(os.listdir(migration_dir), key=migration_sort_key):
        filepath = migration_dir / Path(filename)
        up, down = parse_migration(filepath)
        ups.extend((filename, stmt) for stmt in up)
        downs.extend((filename, stmt) for stmt in down)
    downs.reverse()
    return ups, downs


@pytest.fixture()
async def init_migration() -> AsyncGenerator[None]:
    config = PostgresConfig()
    base_database = os.environ.get("PG_DATABASE_BASE", config.database)
    os.environ.setdefault("PG_DATABASE_BASE", base_database)
    unique_suffix = uuid.uuid4().hex[:6]
    unique_database = f"{base_database}_{unique_suffix}"
    config.database = "postgres"
    pool = await make_pool(config)
    await pool.execute(f"DROP DATABASE IF EXISTS {unique_database}")
    await pool.execute(f"CREATE DATABASE {unique_database}")
    await pool.close()
    config.database = unique_database
    os.environ["PG_DATABASE"] = unique_database

    up_list, down_list = parse_migrations(path=os.getcwd())
    try:
        pool = await make_pool(config)
        for _, migration in up_list:
            # print(f"[migration up] {migration_name}")
            await pool.execute(migration)
        await pool.close()
        yield
    finally:
        pool = await make_pool(config)
        for _, migration in down_list:
            # print(f"[migration down] {migration_name}")
            await pool.execute(migration)
        await pool.close()
        config.database = "postgres"
        cleanup_pool = await make_pool(config)
        await cleanup_pool.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = $1 AND pid <> pg_backend_pid()
            """,
            unique_database,
        )
        await cleanup_pool.execute(f"DROP DATABASE IF EXISTS {unique_database}")
        await cleanup_pool.close()
        os.environ["PG_DATABASE"] = base_database


@pytest.fixture()
async def container(
    init_migration: Any,  # noqa: ANN401
) -> AsyncGenerator[AsyncContainer]:  # noqa: ANN401
    container = make_async_container(
        FastapiProvider(),
        PostgresProvider(),
        InfrastructureProvider(),
        UsecaseProvider(),
    )
    try:
        yield container
    finally:
        await container.close()


@pytest.fixture()
async def tm(container: AsyncContainer) -> AsyncGenerator[TransactionManagerProto]:
    yield await container.get(TransactionManagerProto)


@pytest.fixture()
async def pool(container: AsyncContainer) -> AsyncGenerator[Pool]:
    yield await container.get(Pool)


@pytest.fixture()
async def user_id(container: AsyncContainer) -> AsyncGenerator[types.UserID]:
    pool = await container.get(Pool)
    user_id: uuid.UUID = uuid7()
    async with pool.acquire() as conn:
        await conn.execute("INSERT INTO users(id) VALUES ($1)", user_id)
    yield types.UserID(user_id)


@pytest.fixture()
async def task_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.TaskRepositoryProto]:
    yield await container.get(ports.TaskRepositoryProto)


@pytest.fixture()
async def user_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.UserIdentityRepositoryProto]:
    yield await container.get(ports.UserIdentityRepositoryProto)


@pytest.fixture()
async def telegram_identity_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.TelegramIdentityRepositoryProto]:
    yield await container.get(ports.TelegramIdentityRepositoryProto)


@pytest.fixture()
async def web_identity_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.WebIdentityRepositoryProto]:
    yield await container.get(ports.WebIdentityRepositoryProto)


@pytest.fixture()
async def user_session_repository(
    container: AsyncContainer,
) -> AsyncGenerator[ports.UserSessionRepositoryProto]:
    yield await container.get(ports.UserSessionRepositoryProto)
