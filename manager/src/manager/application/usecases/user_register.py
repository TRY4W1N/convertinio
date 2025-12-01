from pglib.txmanager.proto import TransactionManagerProto

from manager.application.dto.user import UserRegisterDTO
from manager.application.ports.user_repository import UserRepositoryProto
from manager.domain.models.user import User


class UserRegisterUsecase:
    def __init__(
        self, tm: TransactionManagerProto, user_repository: UserRepositoryProto
    ) -> None:
        self.tm = tm
        self.user_repository = user_repository

    async def execute(self, obj: UserRegisterDTO) -> User:
        async with self.tm.begin() as tx:
            user_model = await self.user_repository.register(tx=tx.to_type(), obj=obj)
            await tx.commit()
        return user_model
