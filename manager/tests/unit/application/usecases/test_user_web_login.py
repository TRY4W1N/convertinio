import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import errors
from manager.application.usecases import UserWebLoginUsecase
from manager.application.usecases.config import UsecaseConfig
from manager.domain import models, types


async def test_user_web_login_creates_session() -> None:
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
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_email_and_password = AsyncMock(return_value=identity)

    user_session_repository = Mock()
    user_session_repository.create = AsyncMock()

    usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(WEB_SESSION_TTL_SECONDS=60),
    )

    # Act
    result = await usecase.execute(email="user@example.com", password="secret")

    # Assert
    assert result.identity == identity
    assert isinstance(result.token, str)
    assert result.expires_at > datetime.now(UTC)
    user_session_repository.create.assert_awaited_once()
    tx.commit.assert_awaited_once()


async def test_user_web_login_invalid_credentials_raises() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_email_and_password = AsyncMock(
        side_effect=errors.InvalidCredentialsError("invalid")
    )

    user_session_repository = Mock()
    user_session_repository.create = AsyncMock()

    usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(WEB_SESSION_TTL_SECONDS=60),
    )

    # Act / Assert
    with pytest.raises(errors.InvalidCredentialsError):
        await usecase.execute(email="user@example.com", password="secret")
    user_session_repository.create.assert_not_called()
    tx.commit.assert_not_called()
