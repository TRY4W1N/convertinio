import uuid

from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.domain import models


class TaskGetUsecase:
    def __init__(
        self, tm: TransactionManagerProto, task_repository: ports.TaskRepositoryProto
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, id: uuid.UUID, user_id: uuid.UUID) -> models.Task:
        async with self.tm.begin() as tx:
            task_model = await self.task_repository.get(tx=tx.to_type(), id=id)
        if task_model.user_id != user_id:
            raise errors.NotFoundError.from_id(id)
        return task_model
