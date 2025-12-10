from contextlib import AbstractAsyncContextManager
from typing import Any, Protocol


class TransactionProto(Protocol):
    async def fetch_value(
        self,
        query: str,
        *args: Any,  # noqa: ANN401
    ) -> Any | None: ...  # noqa: ANN401

    async def fetch_row(self, query: str, *args: Any) -> Any | None: ...  # noqa: ANN401

    async def fetch_row_one(
        self,
        query: str,
        *args: Any,  # noqa: ANN401
    ) -> Any: ...  # noqa: ANN401

    async def fetch_rows(self, query: str, args: list[Any]) -> list[Any]:  # noqa: ANN401
        ...

    async def execute(self, query: str, *args: Any) -> None: ...  # noqa: ANN401


class _Transaction(Protocol):
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...

    def to_type(self) -> TransactionProto: ...


class TransactionManagerProto(Protocol):
    def begin(self) -> AbstractAsyncContextManager[_Transaction]: ...
