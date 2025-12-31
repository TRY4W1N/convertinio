from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models, types


class TelegramIdentityRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, obj: dto.TelegramIdentityCreateDTO
    ) -> models.TelegramIdentity: ...

    async def get_by_telegram_user_id(
        self, tx: TransactionProto, telegram_user_id: int
    ) -> models.TelegramIdentity: ...

    async def get_by_user_id(
        self, tx: TransactionProto, user_id: types.UserID
    ) -> models.TelegramIdentity: ...
