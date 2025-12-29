from asyncpg import UniqueViolationError
from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors, ports
from manager.domain import models, types
from manager.infrastructure.repository.utils import is_pg_err


class WebIdentityRepositoryPostgres:
    def __init__(self, password_hasher: ports.PasswordHasherProto) -> None:
        self.password_hasher = password_hasher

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
        RETURNING id, user_id, email, created_at, updated_at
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
            if is_pg_err(e, UniqueViolationError):
                raise errors.UserAlreadyExistsError("Web identity already exists") from e
            raise errors.UserRepositoryError(f"Web identity create error: {e}") from e

        return models.WebIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            email=result.get("email"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_email(self, tx: TransactionProto, email: str) -> models.WebIdentity:
        query = """
        SELECT
            id, user_id, email, created_at, updated_at
        FROM users_web
        WHERE email = $1
        """
        try:
            result = await tx.fetch_row_one(query, email)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(email) from e

        return models.WebIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            email=result.get("email"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_user_id(
        self, tx: TransactionProto, user_id: types.UserID
    ) -> models.WebIdentity:
        query = """
        SELECT
            id, user_id, email, created_at, updated_at
        FROM users_web
        WHERE user_id = $1
        """
        try:
            result = await tx.fetch_row_one(query, user_id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(user_id) from e

        return models.WebIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            email=result.get("email"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_by_email_and_password(
        self, tx: TransactionProto, email: str, password: str
    ) -> models.WebIdentity:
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

        if not self.password_hasher.verify_password(
            password, result.get("password_hash")
        ):
            raise errors.InvalidCredentialsError("Invalid email or password")

        return models.WebIdentity(
            id=result.get("id"),
            user_id=types.UserID(result.get("user_id")),
            email=result.get("email"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )
