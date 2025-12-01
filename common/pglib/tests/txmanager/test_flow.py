import pytest

from pglib.txmanager import TransactionError, TransactionManager
from pglib.txmanager.manager import TransactionClosedError


async def test_begin_rollback_ok(txmanager: TransactionManager) -> None:
    async with txmanager.begin():
        ...


async def test_begin_commit_ok(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        await tx.commit()


async def test_fetchval_ok(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        result = await tx.fetchval("SELECT 1")
    assert result == 1


async def test_double_commit_error(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        await tx.commit()
        with pytest.raises(TransactionClosedError):
            await tx.commit()


async def test_commit_after_rollback_error(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        await tx.rollback()
        with pytest.raises(TransactionClosedError):
            await tx.commit()


async def test_double_rollback_error(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        await tx.rollback()
        with pytest.raises(TransactionClosedError):
            await tx.rollback()


async def test_rollback_after_commit_error(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        await tx.commit()
        with pytest.raises(TransactionClosedError):
            await tx.rollback()


async def test_query_error(txmanager: TransactionManager) -> None:
    async with txmanager.begin() as tx:
        with pytest.raises(TransactionError) as e:
            await tx.fetchval("SELECT")
    with pytest.raises(Exception) as e:
        tx._conn.execute("SELECT 1")
    assert "connection has been released back to the pool" in str(e)
