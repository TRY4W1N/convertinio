from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import models


class WebIdentityRepositoryPostgres:
    async def create(
        self, tx: TransactionProto, obj: dto.WebIdentityCreateDTO
    ) -> models.WebIdentity:
        query = """
        INSERT INTO users_web (
            id, user_id, email, password_hash
        )
        VALUES (
            $1, $2, $3, $4
        )
        RETURNING id, user_id, email, password_hash, created_at, updated_at
        """
        identity_id = uuid7()
        try:
            result = await tx.fetch_row_one(
                query,
                identity_id,
                obj.user_id,
                obj.email,
                obj.password_hash,
            )
        except TransactionError as e:
            if "duplicate key value violates unique constraint" in str(e):
                raise errors.UserAlreadyExistsError("Web identity already exists") from e
            raise errors.UserRepositoryError(f"Web identity create error: {e}") from e

        return models.WebIdentity(
            id=result.get("id"),
            user_id=result.get("user_id"),
            email=result.get("email"),
            password_hash=result.get("password_hash"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_email(self, tx: TransactionProto, email: str) -> models.WebIdentity:
        query = """
        SELECT
            id, user_id, email, password_hash, created_at, updated_at
        FROM users_web
        WHERE email = $1
        """
        try:
            result = await tx.fetch_row_one(query, email)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(email) from e

        return models.WebIdentity(
            id=result.get("id"),
            user_id=result.get("user_id"),
            email=result.get("email"),
            password_hash=result.get("password_hash"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )
