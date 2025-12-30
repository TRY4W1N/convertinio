from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models, types


class WebIdentityRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, obj: dto.WebIdentityCreateDTO
    ) -> models.WebIdentity: ...

    async def get_by_email(
        self, tx: TransactionProto, email: str
    ) -> models.WebIdentity: ...

    async def get_by_user_id(
        self, tx: TransactionProto, user_id: types.UserID
    ) -> models.WebIdentity: ...

    async def get_by_email_and_password(
        self, tx: TransactionProto, email: str, password: str
    ) -> models.WebIdentity: ...
