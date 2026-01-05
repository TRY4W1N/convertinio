from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, ports
from manager.domain import models


class TaskCreateUsecase:
    def __init__(
        self, tm: TransactionManagerProto, task_repository: ports.TaskRepositoryProto
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, obj: dto.TaskCreateDTO) -> models.Task:
        async with self.tm.begin() as tx:
            task_model = await self.task_repository.create_task(tx=tx.to_type(), obj=obj)
            await tx.commit()
        return task_model
