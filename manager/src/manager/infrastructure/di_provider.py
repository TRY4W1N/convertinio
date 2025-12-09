from collections.abc import AsyncIterable

from dishka import Provider, Scope, provide
from rmqlib import RMQBroker, RMQConfig, RMQPublisher
from s3lib import MinioClient, S3Config
from s3lib.proto import S3StorageProto
from structlog import get_logger

from manager.application import ports
from manager.infrastructure.broker.const import (
    QUEUE_TASK_ABOBA,
    QUEUE_TASK_NOTIFY,
    ROOT_EXCHANGE,
)
from manager.infrastructure.repository import (
    TaskRepositoryPostgres,
    UserRepositoryPostgres,
)

logger = get_logger()


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def broker_config(self) -> RMQConfig:
        return RMQConfig()

    @provide(scope=Scope.APP)
    def s3_config(self) -> S3Config:
        return S3Config()

    @provide(scope=Scope.APP)
    async def file_storage(self, s3_config: S3Config) -> AsyncIterable[S3StorageProto]:
        client = MinioClient(config=s3_config)
        try:
            yield client
        finally:
            await client.close()

    @provide(scope=Scope.APP)
    def broker(self, broker_config: RMQConfig) -> RMQBroker:
        return RMQBroker(
            logger=logger,
            config=broker_config,
            exchange=ROOT_EXCHANGE,
            queues=[
                QUEUE_TASK_NOTIFY,
                QUEUE_TASK_ABOBA,
            ],
        )

    @provide(scope=Scope.APP)
    def publisher_aboba(self, broker: RMQBroker) -> RMQPublisher:
        return broker.get_publisher(queue=QUEUE_TASK_ABOBA)

    @provide(scope=Scope.APP)
    def user_repository(self) -> ports.UserRepositoryProto:
        return UserRepositoryPostgres()

    @provide(scope=Scope.APP)
    def task_repository(self) -> ports.TaskRepositoryProto:
        return TaskRepositoryPostgres()
