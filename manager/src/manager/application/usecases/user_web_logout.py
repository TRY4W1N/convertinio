from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports


class UserWebLogoutUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        user_session_repository: ports.UserSessionRepositoryProto,
    ) -> None:
        self.tm = tm
        self.user_session_repository = user_session_repository

    async def execute(self, token: str) -> None:
        async with self.tm.begin() as tx:
            await self.user_session_repository.delete_by_token(
                tx=tx.to_type(),
                token=token,
            )
            await tx.commit()
