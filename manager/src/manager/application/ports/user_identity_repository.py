import uuid
from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.domain import enums, models


class UserIdentityRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, provider: enums.IdentityProvider
    ) -> models.UserIdentity: ...

    async def get(self, tx: TransactionProto, id: uuid.UUID) -> models.UserIdentity: ...
