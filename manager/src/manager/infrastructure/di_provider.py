from dishka import Provider, Scope, provide

from manager.application.ports.user_repository import UserRepositoryProto
from manager.infrastructure.user_repository import UserRepositoryPostgres


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def user_repository(self) -> UserRepositoryProto:
        return UserRepositoryPostgres()
