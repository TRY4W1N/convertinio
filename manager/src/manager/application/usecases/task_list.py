from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, ports
from manager.domain import models


class TaskListUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(
        self,
        user_identity: models.UserIdentity,
        limit: int,
    ) -> list[dto.TaskListItemDTO]:
        async with self.tm.begin() as tx:
            return await self.task_repository.list_tasks_by_user(
                tx=tx.to_type(),
                user_id=user_identity.id,
                limit=limit,
            )
