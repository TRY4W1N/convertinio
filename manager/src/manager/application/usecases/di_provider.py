from dishka import Provider, Scope, provide
from pglib.txmanager.proto import TransactionManagerProto

from manager.application.ports.user_repository import UserRepositoryProto
from manager.application.usecases import user_register


class UsecaseProvider(Provider):
    @provide(scope=Scope.APP)
    def user_register(
        self,
        pg_transaction_manager: TransactionManagerProto,
        user_repository: UserRepositoryProto,
    ) -> user_register.UserRegisterUsecase:
        return user_register.UserRegisterUsecase(
            tm=pg_transaction_manager, user_repository=user_repository
        )
