from types import SimpleNamespace
from unittest.mock import AsyncMock


class FakeState:
    def __init__(self) -> None:
        self.data: dict[str, object] = {}
        self.state: object | None = None
        self.cleared = False

    async def clear(self) -> None:
        self.cleared = True
        self.data = {}
        self.state = None

    async def update_data(self, **kwargs: object) -> None:
        self.data.update(kwargs)

    async def set_state(self, state: object) -> None:
        self.state = state

    async def get_data(self) -> dict[str, object]:
        return dict(self.data)


class FakeContainer:
    def __init__(self, mapping: dict[type[object], object]) -> None:
        self._mapping = mapping

    async def get(self, key: type[object]) -> object:
        return self._mapping[key]


class FakeMessage:
    def __init__(
        self,
        *,
        text: str | None = None,
        video: object | None = None,
        document: object | None = None,
        from_user: object | None = None,
    ) -> None:
        self.text = text
        self.video = video
        self.document = document
        self.from_user = from_user
        self.answer = AsyncMock()


def build_user(user_id: int = 123, username: str | None = "tester") -> object:
    return SimpleNamespace(id=user_id, username=username, full_name="Test User")
