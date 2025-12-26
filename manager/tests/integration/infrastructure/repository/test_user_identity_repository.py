import uuid
from datetime import datetime

import pytest
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.domain import enums


async def test_create_user_creates_row(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
) -> None:
    # Arrange

    # Act
    async with tm.begin() as tx:
        result = await user_repository.create(
            tx=tx.to_type(), provider=enums.IdentityProvider.TELEGRAM
        )
        await tx.commit()

    # Assert
    assert result.id is not None
    assert result.provider == enums.IdentityProvider.TELEGRAM
    assert isinstance(result.created_at, datetime)
    assert isinstance(result.updated_at, datetime)


async def test_get_user_by_id_returns_user(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
) -> None:
    # Arrange
    async with tm.begin() as tx:
        created = await user_repository.create(
            tx=tx.to_type(), provider=enums.IdentityProvider.WEB
        )
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await user_repository.get(tx=tx.to_type(), id=created.id)

    # Assert
    assert result.id == created.id
    assert result.provider == enums.IdentityProvider.WEB


async def test_get_user_missing_raises_not_found(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
) -> None:
    # Arrange
    missing_id = uuid.uuid4()

    # Act / Assert
    async with tm.begin() as tx:
        with pytest.raises(errors.NotFoundError):
            await user_repository.get(tx=tx.to_type(), id=missing_id)
