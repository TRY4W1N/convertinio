from collections.abc import AsyncIterable

from aiogram import Bot
from common.broker import (
    QUEUE_FILE_ANALYSIS_NOTIFY,
    QUEUE_FILE_ANALYSIS_PROCESSING,
    QUEUE_TASK_NOTIFY,
    QUEUE_TASK_PROCESSING,
    ROOT_EXCHANGE,
)
from dishka import Provider, Scope, provide
from logs import get_logger
from rmqlib import RMQBroker, RMQConfig
from s3lib import RustFSClient, S3Config
from s3lib.proto import S3StorageProto

from manager.application import ports
from manager.infrastructure.broker import FileAnalysisPublisherRMQ, TaskPublisherRMQ
from manager.infrastructure.repository import (
    TaskRepositoryPostgres,
    TelegramIdentityRepositoryPostgres,
    UserIdentityRepositoryPostgres,
    UserSessionRepositoryPostgres,
    WebIdentityRepositoryPostgres,
)
from manager.infrastructure.security import AuthorizationService, PBKDF2PasswordHasher
from manager.infrastructure.storage.file_storage import FileStorage
from manager.infrastructure.telegram.config import TelegramConfig
from manager.infrastructure.telegram.file_storage import TelegramFileStorage
from manager.infrastructure.telegram.notifier import TelegramNotifier

logger = get_logger()


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def broker_config(self) -> RMQConfig:
        return RMQConfig()

    @provide(scope=Scope.APP)
    def s3_config(self) -> S3Config:
        return S3Config()

    @provide(scope=Scope.APP)
    def telegram_config(self) -> TelegramConfig:
        return TelegramConfig()

    @provide(scope=Scope.APP)
    def broker(self, broker_config: RMQConfig) -> RMQBroker:
        return RMQBroker(
            logger=logger,  # type: ignore[arg-type]
            config=broker_config,
            exchange=ROOT_EXCHANGE,
            queues=[
                QUEUE_TASK_NOTIFY,
                QUEUE_TASK_PROCESSING,
                QUEUE_FILE_ANALYSIS_PROCESSING,
                QUEUE_FILE_ANALYSIS_NOTIFY,
            ],
        )

    @provide(scope=Scope.APP)
    async def s3_client(self, s3_config: S3Config) -> AsyncIterable[S3StorageProto]:
        client = RustFSClient(config=s3_config)
        try:
            yield client
        finally:
            await client.close()

    @provide(scope=Scope.APP)
    def file_storage(self, s3_client: S3StorageProto) -> ports.FileStorageProto:
        return FileStorage(s3_storage=s3_client)

    @provide(scope=Scope.APP)
    async def telegram_file_storage(
        self, telegram_bot: Bot, telegram_config: TelegramConfig
    ) -> AsyncIterable[ports.TelegramFileStorageProto]:
        storage = TelegramFileStorage(
            bot=telegram_bot,
            timeout_seconds=telegram_config.TIMEOUT_SECONDS,
            retry_max_time_seconds=telegram_config.RETRY_MAX_TIME_SECONDS,
            retry_max_tries=telegram_config.RETRY_MAX_TRIES,
        )
        yield storage

    @provide(scope=Scope.APP)
    def telegram_notifier(
        self, telegram_bot: Bot, telegram_config: TelegramConfig
    ) -> ports.TelegramNotifierProto:
        return TelegramNotifier(
            bot=telegram_bot,
            timeout_seconds=telegram_config.TIMEOUT_SECONDS,
            retry_max_time_seconds=telegram_config.RETRY_MAX_TIME_SECONDS,
            retry_max_tries=telegram_config.RETRY_MAX_TRIES,
        )

    @provide(scope=Scope.APP)
    async def telegram_bot(self, telegram_config: TelegramConfig) -> AsyncIterable[Bot]:
        bot = Bot(token=telegram_config.BOT_TOKEN)
        try:
            yield bot
        finally:
            await bot.session.close()

    @provide(scope=Scope.APP)
    def user_repository(self) -> ports.UserIdentityRepositoryProto:
        return UserIdentityRepositoryPostgres()

    @provide(scope=Scope.APP)
    def user_session_repository(self) -> ports.UserSessionRepositoryProto:
        return UserSessionRepositoryPostgres()

    @provide(scope=Scope.APP)
    def telegram_identity_repository(self) -> ports.TelegramIdentityRepositoryProto:
        return TelegramIdentityRepositoryPostgres()

    @provide(scope=Scope.APP)
    def web_identity_repository(
        self, password_hasher: ports.PasswordHasherProto
    ) -> ports.WebIdentityRepositoryProto:
        return WebIdentityRepositoryPostgres(password_hasher=password_hasher)

    @provide(scope=Scope.APP)
    def password_hasher(self) -> ports.PasswordHasherProto:
        return PBKDF2PasswordHasher()

    @provide(scope=Scope.APP)
    def authorization_service(self) -> ports.AuthorizationServiceProto:
        return AuthorizationService()

    @provide(scope=Scope.APP)
    def task_repository(self) -> ports.TaskRepositoryProto:
        return TaskRepositoryPostgres()

    @provide(scope=Scope.APP)
    def task_publisher(self, broker: RMQBroker) -> ports.TaskPublisherProto:
        publisher = broker.get_publisher(queue=QUEUE_TASK_PROCESSING)
        return TaskPublisherRMQ(publisher=publisher)

    @provide(scope=Scope.APP)
    def file_analysis_publisher(
        self, broker: RMQBroker
    ) -> ports.FileAnalysisPublisherProto:
        publisher = broker.get_publisher(queue=QUEUE_FILE_ANALYSIS_PROCESSING)
        return FileAnalysisPublisherRMQ(publisher=publisher)
