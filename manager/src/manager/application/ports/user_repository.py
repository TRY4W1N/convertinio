from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.application.dto.user import UserRegisterDTO
from manager.domain.models.user import User


class UserRepositoryProto(Protocol):
    async def register(self, tx: TransactionProto, obj: UserRegisterDTO) -> User: ...
