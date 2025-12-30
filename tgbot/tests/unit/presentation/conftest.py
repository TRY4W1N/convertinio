from collections.abc import Callable
from typing import TypedDict, Unpack

import pytest

from tests.unit.presentation.stub import (
    FakeContainer,
    FakeMessage,
    FakeState,
    build_user,
)


class MessageFactoryKwargs(TypedDict, total=False):
    text: str | None
    video: object | None
    document: object | None
    from_user: object | None


@pytest.fixture()
def user() -> object:
    return build_user()


@pytest.fixture()
def state() -> FakeState:
    return FakeState()


@pytest.fixture()
def message_factory(user: object) -> Callable[..., FakeMessage]:
    def _factory(**kwargs: Unpack[MessageFactoryKwargs]) -> FakeMessage:
        if "from_user" not in kwargs:
            kwargs["from_user"] = user
        return FakeMessage(**kwargs)

    return _factory


@pytest.fixture()
def container_factory() -> Callable[[dict[type[object], object]], FakeContainer]:
    def _factory(mapping: dict[type[object], object]) -> FakeContainer:
        return FakeContainer(mapping)

    return _factory
