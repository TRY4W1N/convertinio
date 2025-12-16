import logging
from contextlib import AbstractAsyncContextManager
from typing import Any, Self

import asyncpg
import orjson
from asyncpg import Connection as AsyncpgConnection
from asyncpg import InterfaceError
from asyncpg.transaction import Transaction as AsyncpgTransaction

logger = logging.getLogger(__name__)


class TransactionError(Exception): ...


class TransactionClosedError(TransactionError): ...


class TransactionNoReturnError(TransactionError): ...


class TransactionManyRowsError(TransactionError): ...


_ALREADY_COMMITTED_MSG = "transaction is already committed"
_ALREADY_ROLLEDBACK_MSG = "transaction is already rolled back"


class Transaction:
    def __init__(self, conn: AsyncpgConnection, tx: AsyncpgTransaction) -> None:
        self._conn = conn
        self._tx = tx

    async def fetch_value(self, query: str, *args: Any) -> Any | None:  # noqa: ANN401
        try:
            return await self._conn.fetchval(query, *args)
        except Exception as e:
            raise TransactionError(f"Fetchval query failed: {e}") from e

    async def fetch_row(self, query: str, *args: Any) -> Any | None:  # noqa: ANN401
        # TODO TEST INSERT WITH RETURNING
        try:
            return await self._conn.fetchrow(query, *args)
        except Exception as e:
            raise TransactionError(f"Fetchrow query failed: {e}") from e

    async def fetch_row_one(self, query: str, *args: Any) -> Any | None:  # noqa: ANN401
        # TODO TEST INSERT WITH RETURNING
        try:
            result = await self._conn.fetchrow(query, *args)
        except Exception as e:
            raise TransactionError(f"Fetchrow query failed: {e}") from e
        if result is None:
            raise TransactionNoReturnError("No return")
        return result

    async def fetch_rows(
        self,
        query: str,
        args: list[Any],  # noqa: ANN401
    ) -> list[Any]:  # noqa: ANN401
        # TODO TEST
        try:
            result: list[Any] = await self._conn.fetch(query, *args)
        except Exception as e:
            raise TransactionError(f"Fetchrow query failed: {e}") from e
        return result

    async def execute(self, query: str, *args: Any) -> None:  # noqa: ANN401
        # TODO TEST INSERT
        try:
            await self._conn.execute(query, *args)
        except Exception as e:
            raise TransactionError(f"Execute query failed: {e}") from e

    async def commit(self) -> None:
        try:
            logger.debug("transaction commit")
            await self._tx.commit()
        except InterfaceError as e:
            if _ALREADY_COMMITTED_MSG in str(e) or _ALREADY_ROLLEDBACK_MSG in str(e):
                raise TransactionClosedError() from e
            raise

    async def rollback(self) -> None:
        try:
            logger.debug("transaction rollback")
            await self._tx.rollback()
        except InterfaceError as e:
            if _ALREADY_COMMITTED_MSG in str(e) or _ALREADY_ROLLEDBACK_MSG in str(e):
                raise TransactionClosedError() from e
            raise

    def to_type(self) -> Self:
        return self


class TransactionContext:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def __aenter__(self) -> Transaction:
        self._conn = await self._pool.acquire()
        await self._conn.set_type_codec(
            "jsonb",
            encoder=lambda x: orjson.dumps(x).decode(),
            decoder=orjson.loads,
            schema="pg_catalog",
        )
        self._tx = self._conn.transaction()
        await self._tx.start()
        logger.debug("transaction open")
        return Transaction(conn=self._conn, tx=self._tx)

    async def __aexit__(self, exc_type, exc, tb) -> None:  # type: ignore[no-untyped-def]  # noqa: ANN001
        if self._conn is None:
            return
        if self._tx is not None and self._conn.is_in_transaction():
            await self._tx.rollback()
        await self._pool.release(self._conn)
        self._conn = None
        self._tx = None
        logger.debug("transaction close")


class TransactionManager:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    def begin(self) -> AbstractAsyncContextManager[Transaction]:
        return TransactionContext(pool=self._pool)
