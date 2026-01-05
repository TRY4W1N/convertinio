from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import models, types

logger = get_logger()


class TaskMarkReadyUsecase:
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
        self, task_id: types.TaskID, user_identity: models.UserIdentity
    ) -> dto.TaskStatusDTO:
        update_obj = dto.TaskUpdateStatusDTO(
            id=task_id, status=enums.TaskStatus.READY_TO_QUEUE
        )
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(), user_identity=user_identity, task_id=task_id
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(task_id)
            obj = await self.task_repository.set_task_status(
                tx=tx.to_type(), obj=update_obj
            )
            await tx.commit()
        logger.info("Task marked ready")
        return obj
