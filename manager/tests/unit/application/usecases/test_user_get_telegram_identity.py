import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

from manager.application.usecases import UserGetTelegramIdentityUsecase
from manager.domain import models, types


async def test_user_get_telegram_identity_returns_identity() -> None:
    # Arrange
    identity = models.TelegramIdentity(
        id=uuid.uuid4(),
        user_id=types.UserID(uuid.uuid4()),
        telegram_user_id=123,
        username="tg_user",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_telegram_user_id = AsyncMock(
        return_value=identity
    )

    usecase = UserGetTelegramIdentityUsecase(
        tm=tm,
        telegram_identity_repository=telegram_identity_repository,
    )

    # Act
    result = await usecase.execute(telegram_user_id=123)

    # Assert
    assert result == identity
    telegram_identity_repository.get_by_telegram_user_id.assert_awaited_once_with(
        tx=tx, telegram_user_id=123
    )
