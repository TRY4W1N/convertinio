from dishka import Provider, Scope, provide
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.application.usecases.task_create import TaskCreateUsecase
from manager.application.usecases.task_get import TaskGetUsecase
from manager.application.usecases.task_notify_handler import TaskNotifyHandleUsecase


class UsecaseProvider(Provider):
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
        return TaskGetUsecase(tm=pg_transaction_manager, task_repository=task_repository)

    @provide(scope=Scope.APP)
    def task_notify_handle(
        self,
    ) -> TaskNotifyHandleUsecase:
        return TaskNotifyHandleUsecase()
