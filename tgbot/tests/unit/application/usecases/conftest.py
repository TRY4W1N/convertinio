from uuid import UUID, uuid4

import pytest

from tests.unit.application.usecases.stub import FakeManagerClient
from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase


@pytest.fixture()
def task_id() -> UUID:
    return uuid4()


@pytest.fixture()
def user_id() -> int:
    return 123


@pytest.fixture()
def manager_client(task_id: UUID) -> FakeManagerClient:
    return FakeManagerClient(task_id)


@pytest.fixture()
def subtitling_usecase(manager_client: FakeManagerClient) -> SubtitlingUsecase:
    return SubtitlingUsecase(manager_client)


@pytest.fixture()
def register_telegram_usecase(
    manager_client: FakeManagerClient,
) -> RegisterTelegramUsecase:
    return RegisterTelegramUsecase(manager_client)
