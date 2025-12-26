import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import dto, errors
from manager.application.usecases import UserRegisterWebUsecase
from manager.domain import enums, models


async def test_user_register_web_registers_and_commits() -> None:
    # Arrange
    user = models.UserIdentity(
        id=uuid.uuid4(),
        provider=enums.IdentityProvider.WEB,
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

    web_identity_repository = Mock()
    web_identity_repository.get_by_email = AsyncMock(
        side_effect=errors.NotFoundError("missing")
    )
    web_identity_repository.create = AsyncMock()

    password_hasher = Mock()
    password_hasher.hash_password = Mock(return_value="hash")

    usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )
    obj = dto.UserRegisterWebDTO(email="user@example.com", password="secret")

    # Act
    result = await usecase.execute(obj=obj)

    # Assert
    assert result == user
    web_identity_repository.get_by_email.assert_awaited_once()
    user_repository.create.assert_awaited_once_with(
        tx=tx, provider=enums.IdentityProvider.WEB
    )
    web_identity_repository.create.assert_awaited_once()
    tx.commit.assert_awaited_once()


async def test_user_register_web_duplicate_raises_error() -> None:
    # Arrange
    user = models.UserIdentity(
        id=uuid.uuid4(),
        provider=enums.IdentityProvider.WEB,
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

    web_identity_repository = Mock()
    web_identity_repository.get_by_email = AsyncMock(return_value=Mock())

    password_hasher = Mock()
    password_hasher.hash_password = Mock(return_value="hash")

    usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )
    obj = dto.UserRegisterWebDTO(email="user@example.com", password="secret")

    # Act / Assert
    with pytest.raises(errors.UserAlreadyExistsError):
        await usecase.execute(obj=obj)
