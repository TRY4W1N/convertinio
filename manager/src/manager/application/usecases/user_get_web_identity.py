from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.domain import models


class UserGetWebIdentityUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        password_hasher: ports.PasswordHasherProto,
    ) -> None:
        self.tm = tm
        self.web_identity_repository = web_identity_repository
        self.password_hasher = password_hasher

    async def execute(self, email: str, password: str) -> models.WebIdentity:
        async with self.tm.begin() as tx:
            identity = await self.web_identity_repository.get_by_email(
                tx=tx.to_type(), email=email
            )
        if not self.password_hasher.verify_password(password, identity.password_hash):
            raise errors.InvalidCredentialsError("Invalid email or password")
        return identity
