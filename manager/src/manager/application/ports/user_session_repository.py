from datetime import datetime
from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.domain import models, types


class UserSessionRepositoryProto(Protocol):
    async def get_user_id_by_token(
        self, tx: TransactionProto, token: str
    ) -> types.UserID: ...

    async def delete_by_token(self, tx: TransactionProto, token: str) -> None: ...

    async def create(
        self,
        tx: TransactionProto,
        user_id: types.UserID,
        token: str,
        expires_at: datetime,
    ) -> models.UserSession: ...
