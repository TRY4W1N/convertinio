from dishka import Provider, Scope, provide
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.proto import S3StorageProto

from manager.application import ports
from manager.application.usecases.config import UsecaseConfig
from manager.application.usecases.task_create import TaskCreateUsecase
from manager.application.usecases.task_file_upload import TaskFileUploadUsecase
from manager.application.usecases.task_get import TaskGetUsecase
from manager.application.usecases.task_notify_handler import TaskNotifyHandleUsecase


class UsecaseProvider(Provider):

    @provide(scope=Scope.APP)
    def usecase_config(self) -> UsecaseConfig:
        return UsecaseConfig()

    @provide(scope=Scope.APP)
    def task_create(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> TaskCreateUsecase:
        return TaskCreateUsecase(
            tm=pg_transaction_manager, task_repository=task_repository
        )

    @provide(scope=Scope.APP)
    def task_get(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> TaskGetUsecase:
        return TaskGetUsecase(
            tm=pg_transaction_manager, task_repository=task_repository
        )

    @provide(scope=Scope.APP)
    def task_file_upload(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_storage: S3StorageProto,
        usecase_config: UsecaseConfig,
    ) -> TaskFileUploadUsecase:
        return TaskFileUploadUsecase(
            tm=pg_transaction_manager,
            file_storage=file_storage,
            task_repository=task_repository,
            upload_dir_name=usecase_config.upload_dir_name,
            upload_file_ttl=usecase_config.upload_file_ttl,
        )

    @provide(scope=Scope.APP)
    def task_notify_handle(
        self,
    ) -> TaskNotifyHandleUsecase:
        return TaskNotifyHandleUsecase()
