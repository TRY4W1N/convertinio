import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import errors
from manager.application.usecases import UserGetWebIdentityUsecase
from manager.domain import models


async def test_user_get_web_identity_returns_identity() -> None:
    # Arrange
    identity = models.WebIdentity(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        email="user@example.com",
        password_hash="hash",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_email = AsyncMock(return_value=identity)

    password_hasher = Mock()
    password_hasher.verify_password = Mock(return_value=True)

    usecase = UserGetWebIdentityUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )

    # Act
    result = await usecase.execute(email="user@example.com", password="secret")

    # Assert
    assert result == identity
    web_identity_repository.get_by_email.assert_awaited_once_with(
        tx=tx, email="user@example.com"
    )
    password_hasher.verify_password.assert_called_once_with("secret", "hash")


async def test_user_get_web_identity_invalid_password_raises() -> None:
    # Arrange
    identity = models.WebIdentity(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        email="user@example.com",
        password_hash="hash",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_email = AsyncMock(return_value=identity)

    password_hasher = Mock()
    password_hasher.verify_password = Mock(return_value=False)

    usecase = UserGetWebIdentityUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        password_hasher=password_hasher,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidCredentialsError):
        await usecase.execute(email="user@example.com", password="wrong")
