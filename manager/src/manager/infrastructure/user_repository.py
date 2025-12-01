from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application.dto.user import UserRegisterDTO
from manager.domain.models.user import User


class UserRepositoryPostgres:
    async def register(self, tx: TransactionProto, obj: UserRegisterDTO) -> User:
        user_id = uuid7()
        # TODO Insert to database
        return User(id=user_id, username=obj.username, telegram_id=obj.telegram_id)
