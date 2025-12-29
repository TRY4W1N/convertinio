import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from asyncpg import UniqueViolationError
from pglib.txmanager import TransactionError, TransactionNoReturnError

from manager.application import errors
from manager.domain import types
from manager.infrastructure.repository.web_identity_repository import (
    WebIdentityRepositoryPostgres,
)


async def test_create_returns_web_identity() -> None:
    # Arrange
    now = datetime.now(UTC)
    user_id = uuid.uuid4()
    row = {
        "id": uuid.uuid4(),
        "user_id": user_id,
        "email": "user@example.com",
        "created_at": now,
        "updated_at": now,
    }
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value=row)
    password_hasher = Mock()
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act
    result = await repo.create(
        tx=tx,
        obj=Mock(
            user_id=types.UserID(user_id),
            email=row["email"],
            password_hash="hash",
        ),
    )

    # Assert
    assert result.user_id == types.UserID(user_id)
    assert result.email == row["email"]
    assert result.created_at == now
    assert result.updated_at == now


async def test_create_duplicate_raises_user_exists() -> None:
    # Arrange
    async def _raise(*args: object, **kwargs: object) -> None:
        raise TransactionError("fail") from UniqueViolationError()

    tx = Mock()
    tx.fetch_row_one = AsyncMock(side_effect=_raise)
    password_hasher = Mock()
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act / Assert
    with pytest.raises(errors.UserAlreadyExistsError):
        await repo.create(
            tx=tx,
            obj=Mock(
                user_id=types.UserID(uuid.uuid4()),
                email="user@example.com",
                password_hash="hash",
            ),
        )


async def test_get_by_email_missing_raises_not_found() -> None:
    # Arrange
    tx = Mock()
    tx.fetch_row_one = AsyncMock(side_effect=TransactionNoReturnError("missing"))
    password_hasher = Mock()
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await repo.get_by_email(tx=tx, email="missing@example.com")


async def test_get_by_user_id_missing_raises_not_found() -> None:
    # Arrange
    tx = Mock()
    tx.fetch_row_one = AsyncMock(side_effect=TransactionNoReturnError("missing"))
    password_hasher = Mock()
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await repo.get_by_user_id(tx=tx, user_id=types.UserID(uuid.uuid4()))


async def test_get_by_email_and_password_invalid_raises() -> None:
    # Arrange
    user_id = uuid.uuid4()
    row = {
        "id": uuid.uuid4(),
        "user_id": user_id,
        "email": "user@example.com",
        "password_hash": "hash",
        "created_at": datetime.now(UTC),
        "updated_at": datetime.now(UTC),
    }
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value=row)
    password_hasher = Mock()
    password_hasher.verify_password = Mock(return_value=False)
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act / Assert
    with pytest.raises(errors.InvalidCredentialsError):
        await repo.get_by_email_and_password(
            tx=tx, email="user@example.com", password="wrong"
        )


async def test_get_by_email_and_password_returns_identity() -> None:
    # Arrange
    now = datetime.now(UTC)
    user_id = uuid.uuid4()
    row = {
        "id": uuid.uuid4(),
        "user_id": user_id,
        "email": "user@example.com",
        "password_hash": "hash",
        "created_at": now,
        "updated_at": now,
    }
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value=row)
    password_hasher = Mock()
    password_hasher.verify_password = Mock(return_value=True)
    repo = WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    # Act
    result = await repo.get_by_email_and_password(
        tx=tx, email="user@example.com", password="secret"
    )

    # Assert
    assert result.user_id == types.UserID(user_id)
    assert result.email == row["email"]
    assert result.created_at == now
    assert result.updated_at == now
