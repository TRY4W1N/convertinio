from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.domain import models


class UserGetWebIdentityUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.web_identity_repository = web_identity_repository

    async def execute(self, email: str, password: str) -> models.WebIdentity:
        async with self.tm.begin() as tx:
            identity = await self.web_identity_repository.get_by_email_and_password(
                tx=tx.to_type(),
                email=email,
                password=password,
            )
        return identity
