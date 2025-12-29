import uuid
from unittest.mock import AsyncMock, Mock

from pglib.txmanager import TransactionNoReturnError

from manager.domain import models, types
from manager.infrastructure.security.authorization_service import AuthorizationService


async def test_is_owner_task_returns_false_when_missing() -> None:
    # Arrange
    tx = Mock()
    tx.fetch_row_one = AsyncMock(side_effect=TransactionNoReturnError("missing"))
    user_identity = models.UserIdentity(
        id=types.UserID(uuid.uuid4()),
        created_at=Mock(),
        updated_at=Mock(),
    )
    service = AuthorizationService()

    # Act
    result = await service.is_owner_task(
        tx=tx, user_identity=user_identity, task_id=types.TaskID(uuid.uuid4())
    )

    # Assert
    assert result is False


async def test_is_owner_task_returns_true_when_owner() -> None:
    # Arrange
    user_id = types.UserID(uuid.uuid4())
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value={"user_id": user_id})
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=Mock(),
        updated_at=Mock(),
    )
    service = AuthorizationService()

    # Act
    result = await service.is_owner_task(
        tx=tx, user_identity=user_identity, task_id=types.TaskID(uuid.uuid4())
    )

    # Assert
    assert result is True


async def test_is_owner_task_returns_false_when_not_owner() -> None:
    # Arrange
    tx = Mock()
    tx.fetch_row_one = AsyncMock(return_value={"user_id": types.UserID(uuid.uuid4())})
    user_identity = models.UserIdentity(
        id=types.UserID(uuid.uuid4()),
        created_at=Mock(),
        updated_at=Mock(),
    )
    service = AuthorizationService()

    # Act
    result = await service.is_owner_task(
        tx=tx, user_identity=user_identity, task_id=types.TaskID(uuid.uuid4())
    )

    # Assert
    assert result is False
