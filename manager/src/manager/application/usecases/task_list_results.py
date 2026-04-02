from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.application.usecases.base import BaseTaskResultAccessUsecase
from manager.domain import models, types


class TaskListResultsUsecase(BaseTaskResultAccessUsecase):
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> None:
        super().__init__(
            tm=tm,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    async def execute(
        self,
        task_id: types.TaskID,
        user_identity: models.UserIdentity,
    ) -> list[models.TaskResult]:
        async with self.tm.begin() as tx:
            await self._ensure_owner_success_task(
                tx=tx,
                task_id=task_id,
                user_identity=user_identity,
            )
            results = await self.task_repository.list_task_results_by_task(
                tx=tx.to_type(),
                task_id=task_id,
            )
            if len(results) == 0:
                raise errors.ResultNotReadyError("task results are not ready")
            return results
