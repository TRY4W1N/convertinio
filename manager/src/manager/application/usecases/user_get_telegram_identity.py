from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.domain import models


class UserGetTelegramIdentityUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.telegram_identity_repository = telegram_identity_repository

    async def execute(self, telegram_user_id: int) -> models.TelegramIdentity:
        async with self.tm.begin() as tx:
            return await self.telegram_identity_repository.get_by_telegram_user_id(
                tx=tx.to_type(), telegram_user_id=telegram_user_id
            )
