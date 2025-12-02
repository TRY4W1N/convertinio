from dishka import Provider, Scope, provide

from manager.application import ports
from manager.infrastructure.repository import (
    TaskRepositoryPostgres,
    UserRepositoryPostgres,
)


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def user_repository(self) -> ports.UserRepositoryProto:
        return UserRepositoryPostgres()

    @provide(scope=Scope.APP)
    def task_repository(self) -> ports.TaskRepositoryProto:
        return TaskRepositoryPostgres()
