from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto, _Transaction

from manager.application import errors, ports
from manager.domain import models, types


class BaseTaskResultAccessUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.authorization_service = authorization_service

    async def _ensure_owner_success_task(
        self,
        tx: _Transaction,
        task_id: types.TaskID,
        user_identity: models.UserIdentity,
    ) -> models.Task:
        is_owner = await self.authorization_service.is_owner_task(
            tx=tx.to_type(), user_identity=user_identity, task_id=task_id
        )
        if not is_owner:
            raise errors.NotFoundError.from_id(task_id)

        task = await self.task_repository.get_task(tx=tx.to_type(), id=task_id)
        if task.status != enums.TaskStatus.SUCCESS:
            raise errors.ResultNotReadyError("task result is not ready")
        return task
