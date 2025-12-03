from dishka import Provider, Scope, provide
from faststream.rabbit import RabbitBroker
from rmq.exchange import ROOT_EXCHANGE

from manager.application import ports
from manager.infrastructure.broker.queue import QUEUE_TASK_ABOBA
from manager.infrastructure.repository import (
    TaskRepositoryPostgres,
    UserRepositoryPostgres,
)


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def publisher_aboba(self, broker: RabbitBroker) -> ports.TaskPublisherProto:
        # TODO JUST FOR TEST
        return broker.publisher(queue=QUEUE_TASK_ABOBA, exchange=ROOT_EXCHANGE)  # type: ignore[return-value]

    @provide(scope=Scope.APP)
    def user_repository(self) -> ports.UserRepositoryProto:
        return UserRepositoryPostgres()

    @provide(scope=Scope.APP)
    def task_repository(self) -> ports.TaskRepositoryProto:
        return TaskRepositoryPostgres()
