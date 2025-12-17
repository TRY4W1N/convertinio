import uuid

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports


class TaskMarkReadyUsecase:
    def __init__(
        self, tm: TransactionManagerProto, task_repository: ports.TaskRepositoryProto
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, task_id: uuid.UUID, user_id: uuid.UUID) -> dto.TaskStatusDTO:
        update_obj = dto.TaskUpdateStatusDTO(
            id=task_id, status=enums.TaskStatus.READY_TO_QUEUE
        )
        async with self.tm.begin() as tx:
            obj = await self.task_repository.update_status(
                tx=tx.to_type(), obj=update_obj
            )
            await tx.commit()
        if obj.user_id != user_id:
            raise errors.NotFoundError.from_id(task_id)
        return obj
