import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import errors
from manager.application.usecases import UserGetWebIdentityUsecase
from manager.domain import models, types


async def test_user_get_web_identity_returns_identity() -> None:
    # Arrange
    identity = models.WebIdentity(
        id=uuid.uuid4(),
        user_id=types.UserID(uuid.uuid4()),
        email="user@example.com",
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
    web_identity_repository.get_by_email_and_password = AsyncMock(return_value=identity)

    usecase = UserGetWebIdentityUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
    )

    # Act
    result = await usecase.execute(email="user@example.com", password="secret")

    # Assert
    assert result == identity
    web_identity_repository.get_by_email_and_password.assert_awaited_once_with(
        tx=tx, email="user@example.com", password="secret"
    )


async def test_user_get_web_identity_invalid_password_raises() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_email_and_password = AsyncMock(
        side_effect=errors.InvalidCredentialsError("Invalid email or password")
    )

    usecase = UserGetWebIdentityUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidCredentialsError):
        await usecase.execute(email="user@example.com", password="wrong")
