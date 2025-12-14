import uuid

from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums


class TaskMarkReadyUsecase:
    def __init__(
        self, tm: TransactionManagerProto, task_repository: ports.TaskRepositoryProto
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, task_id: uuid.UUID, user_id: uuid.UUID) -> dto.TaskStatusDTO:
        async with self.tm.begin() as tx:
            obj = await self.task_repository.update_status(
                tx=tx.to_type(), id=task_id, status=enums.TaskStatus.READY_TO_QUEUE
            )
            await tx.commit()
        if obj.user_id != user_id:
            raise errors.NotFoundError.from_id(task_id)
        return obj
