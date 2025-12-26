from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums, models


class UserRegisterTelegramUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        user_repository: ports.UserIdentityRepositoryProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.user_repository = user_repository
        self.telegram_identity_repository = telegram_identity_repository

    async def execute(self, obj: dto.UserRegisterTelegramDTO) -> models.UserIdentity:
        async with self.tm.begin() as tx:
            try:
                await self.telegram_identity_repository.get_by_telegram_user_id(
                    tx=tx.to_type(), telegram_user_id=obj.telegram_user_id
                )
            except errors.NotFoundError:
                pass
            else:
                raise errors.UserAlreadyExistsError(
                    "User with telegram_user_id already exists"
                )

            user_model = await self.user_repository.create(
                tx=tx.to_type(), provider=enums.IdentityProvider.TELEGRAM
            )
            identity_obj = dto.TelegramIdentityCreateDTO(
                user_id=user_model.id,
                telegram_user_id=obj.telegram_user_id,
                username=obj.username,
            )
            await self.telegram_identity_repository.create(
                tx=tx.to_type(), obj=identity_obj
            )
            await tx.commit()
        return user_model
