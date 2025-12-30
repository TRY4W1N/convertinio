import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.application.usecases.config import UsecaseConfig
from manager.domain import models


@dataclass(slots=True, frozen=True)
class UserWebLoginResult:
    identity: models.WebIdentity
    token: str
    expires_at: datetime


class UserWebLoginUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        user_session_repository: ports.UserSessionRepositoryProto,
        config: UsecaseConfig,
    ) -> None:
        self.tm = tm
        self.web_identity_repository = web_identity_repository
        self.user_session_repository = user_session_repository
        self.config = config

    async def execute(self, email: str, password: str) -> UserWebLoginResult:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + timedelta(
            seconds=self.config.WEB_SESSION_TTL_SECONDS
        )
        async with self.tm.begin() as tx:
            identity = await self.web_identity_repository.get_by_email_and_password(
                tx=tx.to_type(), email=email, password=password
            )
            await self.user_session_repository.create(
                tx=tx.to_type(),
                user_id=identity.user_id,
                token=token,
                expires_at=expires_at,
            )
            await tx.commit()
        return UserWebLoginResult(identity=identity, token=token, expires_at=expires_at)
