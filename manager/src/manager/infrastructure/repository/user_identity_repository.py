from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import errors
from manager.domain import models, types


class UserIdentityRepositoryPostgres:
    async def create(self, tx: TransactionProto) -> models.UserIdentity:
        query = """
        INSERT INTO users (id)
        VALUES ($1)
        RETURNING id, created_at, updated_at
        """
        user_id = uuid7()
        try:
            result = await tx.fetch_row_one(query, user_id)
        except TransactionError as e:
            raise errors.UserRepositoryError(f"User create error: {e}") from e

        return models.UserIdentity(
            id=types.UserID(result.get("id")),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get(self, tx: TransactionProto, id: types.UserID) -> models.UserIdentity:
        query = """
        SELECT
            id, created_at, updated_at
        FROM users
        WHERE id = $1
        """
        try:
            result = await tx.fetch_row_one(query, id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(id) from e

        return models.UserIdentity(
            id=types.UserID(result.get("id")),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )
