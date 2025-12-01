from contextlib import AbstractAsyncContextManager
from typing import Protocol

from pglib.txmanager.types.implement import Transaction as TransactionImplement


class Transaction(Protocol):
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...

    def to_type(self) -> TransactionImplement: ...


class TransactionManager(Protocol):
    def begin(self) -> AbstractAsyncContextManager[Transaction]: ...
