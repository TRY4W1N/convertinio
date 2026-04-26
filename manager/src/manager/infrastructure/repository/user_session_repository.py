import hashlib
from datetime import datetime

from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import errors
from manager.domain import models, types


class UserSessionRepositoryPostgres:
    async def create(
        self,
        tx: TransactionProto,
        user_id: types.UserID,
        token: str,
        expires_at: datetime,
    ) -> models.UserSession:
        token_hash = _hash_token(token)
        query = """
        INSERT INTO user_sessions (id, user_id, token_hash, expires_at)
        VALUES ($1, $2, $3, $4)
        RETURNING id, user_id, token_hash, created_at, expires_at
        """
        session_id = uuid7()
        result = await tx.fetch_row_one(
            query,
            session_id,
            user_id,
            token_hash,
            expires_at,
        )
        return models.UserSession(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            token_hash=result.get("token_hash"),
            created_at=result.get("created_at"),
            expires_at=result.get("expires_at"),
        )

    async def get_user_id_by_token(
        self, tx: TransactionProto, token: str
    ) -> types.UserID:
        token_hash = _hash_token(token)
        query = """
        SELECT user_id
        FROM user_sessions
        WHERE token_hash = $1
          AND expires_at > NOW()
        """
        try:
            result = await tx.fetch_row_one(query, token_hash)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id("session") from e
        return types.UserID(result.get("user_id"))

    async def delete_by_token(self, tx: TransactionProto, token: str) -> None:
        token_hash = _hash_token(token)
        query = """
        DELETE FROM user_sessions
        WHERE token_hash = $1
        """
        try:
            await tx.execute(query, token_hash)
        except TransactionError as e:
            raise errors.UserRepositoryError(f"User session delete error: {e}") from e


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
