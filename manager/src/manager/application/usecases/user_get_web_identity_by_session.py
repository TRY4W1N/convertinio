from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.domain import models


class UserGetWebIdentityBySessionUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        user_session_repository: ports.UserSessionRepositoryProto,
    ) -> None:
        self.tm = tm
        self.web_identity_repository = web_identity_repository
        self.user_session_repository = user_session_repository

    async def execute(self, token: str) -> models.WebIdentity:
        async with self.tm.begin() as tx:
            user_id = await self.user_session_repository.get_user_id_by_token(
                tx=tx.to_type(), token=token
            )
            return await self.web_identity_repository.get_by_user_id(
                tx=tx.to_type(), user_id=user_id
            )
