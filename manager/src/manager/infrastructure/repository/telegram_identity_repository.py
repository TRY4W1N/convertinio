from asyncpg import UniqueViolationError
from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import models, types
from manager.infrastructure.repository.utils import is_pg_err


class TelegramIdentityRepositoryPostgres:
    async def create(
        self, tx: TransactionProto, obj: dto.TelegramIdentityCreateDTO
    ) -> models.TelegramIdentity:
        query = """
        INSERT INTO users_telegram (
            id, user_id, telegram_user_id, username
        )
        VALUES (
            $1, $2, $3, $4
        )
        RETURNING
            id, user_id, telegram_user_id, username, created_at, updated_at
        """
        identity_id = uuid7()
        try:
            result = await tx.fetch_row_one(
                query,
                identity_id,
                obj.user_id,
                obj.telegram_user_id,
                obj.username,
            )
        except TransactionError as e:
            if is_pg_err(e, UniqueViolationError):
                raise errors.UserAlreadyExistsError(
                    "Telegram identity already exists"
                ) from e
            raise errors.UserRepositoryError(
                f"Telegram identity create error: {e}"
            ) from e

        return models.TelegramIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            telegram_user_id=result.get("telegram_user_id"),
            username=result.get("username"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_telegram_user_id(
        self, tx: TransactionProto, telegram_user_id: int
    ) -> models.TelegramIdentity:
        query = """
        SELECT
            id, user_id, telegram_user_id, username, created_at, updated_at
        FROM users_telegram
        WHERE telegram_user_id = $1
        """
        try:
            result = await tx.fetch_row_one(query, telegram_user_id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(telegram_user_id) from e

        return models.TelegramIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            telegram_user_id=result.get("telegram_user_id"),
            username=result.get("username"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_user_id(
        self, tx: TransactionProto, user_id: types.UserID
    ) -> models.TelegramIdentity:
        query = """
        SELECT
            id, user_id, telegram_user_id, username, created_at, updated_at
        FROM users_telegram
        WHERE user_id = $1
        """
        try:
            result = await tx.fetch_row_one(query, user_id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(user_id) from e

        return models.TelegramIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            telegram_user_id=result.get("telegram_user_id"),
            username=result.get("username"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )
