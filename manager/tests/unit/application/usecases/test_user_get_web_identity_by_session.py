import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest

from manager.application import errors
from manager.application.usecases import UserGetWebIdentityBySessionUsecase
from manager.domain import models, types


async def test_user_get_web_identity_by_session_returns_user() -> None:
    # Arrange
    user_id = types.UserID(uuid.uuid4())
    web_identity = models.WebIdentity(
        id=uuid.uuid4(),
        user_id=user_id,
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
    web_identity_repository.get_by_user_id = AsyncMock(return_value=web_identity)

    user_session_repository = Mock()
    user_session_repository.get_user_id_by_token = AsyncMock(return_value=user_id)

    usecase = UserGetWebIdentityBySessionUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
    )

    # Act
    result = await usecase.execute(token="token")

    # Assert
    assert result == web_identity
    user_session_repository.get_user_id_by_token.assert_awaited_once_with(
        tx=tx, token="token"
    )
    web_identity_repository.get_by_user_id.assert_awaited_once_with(
        tx=tx, user_id=user_id
    )


async def test_user_get_web_identity_by_session_missing_raises() -> None:
    # Arrange
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    web_identity_repository = Mock()
    web_identity_repository.get_by_user_id = AsyncMock()

    user_session_repository = Mock()
    user_session_repository.get_user_id_by_token = AsyncMock(
        side_effect=errors.NotFoundError("missing")
    )

    usecase = UserGetWebIdentityBySessionUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
    )

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await usecase.execute(token="token")
    web_identity_repository.get_by_user_id.assert_not_called()
