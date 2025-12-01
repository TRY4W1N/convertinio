from contextlib import AbstractAsyncContextManager
from typing import Any, Protocol


class TransactionProto(Protocol):
    async def fetchval(self, query: str, *args: Any) -> Any | None: ...  # noqa: ANN401


class _Transaction(Protocol):
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...

    def to_type(self) -> TransactionProto: ...


class TransactionManagerProto(Protocol):
    def begin(self) -> AbstractAsyncContextManager[_Transaction]: ...
