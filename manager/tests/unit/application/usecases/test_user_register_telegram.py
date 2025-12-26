import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import dto, errors
from manager.application.usecases import UserRegisterTelegramUsecase
from manager.domain import enums, models


async def test_user_register_telegram_registers_and_commits() -> None:
    # Arrange
    user = models.UserIdentity(
        id=uuid.uuid4(),
        provider=enums.IdentityProvider.TELEGRAM,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    user_repository = Mock()
    user_repository.create = AsyncMock(return_value=user)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_telegram_user_id = AsyncMock(
        side_effect=errors.NotFoundError("missing")
    )
    telegram_identity_repository.create = AsyncMock()

    usecase = UserRegisterTelegramUsecase(
        tm=tm,
        user_repository=user_repository,
        telegram_identity_repository=telegram_identity_repository,
    )
    obj = dto.UserRegisterTelegramDTO(telegram_user_id=42, username="tester")

    # Act
    result = await usecase.execute(obj=obj)

    # Assert
    assert result == user
    telegram_identity_repository.get_by_telegram_user_id.assert_awaited_once()
    user_repository.create.assert_awaited_once_with(
        tx=tx, provider=enums.IdentityProvider.TELEGRAM
    )
    telegram_identity_repository.create.assert_awaited_once()
    tx.commit.assert_awaited_once()


async def test_user_register_telegram_duplicate_raises_error() -> None:
    # Arrange
    user = models.UserIdentity(
        id=uuid.uuid4(),
        provider=enums.IdentityProvider.TELEGRAM,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    user_repository = Mock()
    user_repository.create = AsyncMock(return_value=user)

    telegram_identity_repository = Mock()
    telegram_identity_repository.get_by_telegram_user_id = AsyncMock(return_value=Mock())

    usecase = UserRegisterTelegramUsecase(
        tm=tm,
        user_repository=user_repository,
        telegram_identity_repository=telegram_identity_repository,
    )
    obj = dto.UserRegisterTelegramDTO(telegram_user_id=42, username="tester")

    # Act / Assert
    with pytest.raises(errors.UserAlreadyExistsError):
        await usecase.execute(obj=obj)
