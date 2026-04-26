from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.domain import models, types


class TaskListFilesUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.authorization_service = authorization_service

    async def execute(
        self,
        task_id: types.TaskID,
        user_identity: models.UserIdentity,
    ) -> list[models.TaskFile]:
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(),
                user_identity=user_identity,
                task_id=task_id,
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(task_id)

            return await self.task_repository.list_task_files_by_task(
                tx=tx.to_type(),
                task_id=task_id,
            )
