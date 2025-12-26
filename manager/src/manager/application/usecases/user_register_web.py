from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums, models


class UserRegisterWebUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        user_repository: ports.UserIdentityRepositoryProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        password_hasher: ports.PasswordHasherProto,
    ) -> None:
        self.tm = tm
        self.user_repository = user_repository
        self.web_identity_repository = web_identity_repository
        self.password_hasher = password_hasher

    async def execute(self, obj: dto.UserRegisterWebDTO) -> models.UserIdentity:
        async with self.tm.begin() as tx:
            try:
                await self.web_identity_repository.get_by_email(
                    tx=tx.to_type(), email=obj.email
                )
            except errors.NotFoundError:
                pass
            else:
                raise errors.UserAlreadyExistsError("User with email already exists")

            user_model = await self.user_repository.create(
                tx=tx.to_type(), provider=enums.IdentityProvider.WEB
            )
            password_hash = self.password_hasher.hash_password(obj.password)
            identity_obj = dto.WebIdentityCreateDTO(
                user_id=user_model.id,
                email=obj.email,
                password_hash=password_hash,
            )
            await self.web_identity_repository.create(tx=tx.to_type(), obj=identity_obj)
            await tx.commit()
        return user_model
