from typing import Any, Protocol


class Transaction(Protocol):
    async def fetchval(self, query: str, *args: Any) -> Any | None: ...  # noqa: ANN401
