import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock

import pytest
from pglib.txmanager import TransactionNoReturnError
from uuid_extensions import uuid7

from manager.application import errors
from manager.domain import types
from manager.infrastructure.repository.user_session_repository import (
    UserSessionRepositoryPostgres,
)


async def test_get_user_id_by_token_returns_user_id() -> None:
    # Arrange
    token = "token"
    user_id = uuid.uuid4()
    expected_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value={"user_id": user_id})
    repo = UserSessionRepositoryPostgres()

    # Act
    result = await repo.get_user_id_by_token(tx=tx, token=token)

    # Assert
    assert result == types.UserID(user_id)
    tx.fetch_row_one.assert_awaited_once_with(
        """
        SELECT user_id
        FROM user_sessions
        WHERE token_hash = $1
          AND expires_at > NOW()
        """,
        expected_hash,
    )


async def test_create_returns_session() -> None:
    # Arrange
    token = "token"
    user_id = types.UserID(uuid.uuid4())
    expires_at = datetime.now(UTC) + timedelta(days=1)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    row = {
        "id": uuid7(),
        "user_id": user_id,
        "token_hash": token_hash,
        "created_at": datetime.now(UTC),
        "expires_at": expires_at,
    }
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value=row)
    repo = UserSessionRepositoryPostgres()

    # Act
    result = await repo.create(
        tx=tx, user_id=user_id, token=token, expires_at=expires_at
    )

    # Assert
    assert result.user_id == user_id
    assert result.token_hash == token_hash
    assert result.expires_at == expires_at
    tx.fetch_row_one.assert_awaited_once()


async def test_get_user_id_by_token_missing_raises_not_found() -> None:
    # Arrange
    tx = Mock()
    tx.fetch_row_one = AsyncMock(side_effect=TransactionNoReturnError("missing"))
    repo = UserSessionRepositoryPostgres()

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await repo.get_user_id_by_token(tx=tx, token="token")


async def test_delete_by_token_executes_delete_query() -> None:
    # Arrange
    token = "token"
    expected_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    tx = Mock()
    tx.execute = AsyncMock()
    repo = UserSessionRepositoryPostgres()

    # Act
    await repo.delete_by_token(tx=tx, token=token)

    # Assert
    tx.execute.assert_awaited_once_with(
        """
        DELETE FROM user_sessions
        WHERE token_hash = $1
        """,
        expected_hash,
    )
