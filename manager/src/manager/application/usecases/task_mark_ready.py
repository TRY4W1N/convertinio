from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.application.usecases.task_params_validation import (
    normalize_task_params,
    validate_cutting_task_params,
)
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
            task = await self.task_repository.get_task(tx=tx.to_type(), id=task_id)
            if task.type == enums.TaskType.VIDEO_CUTTING:
                try:
                    normalized_params = normalize_task_params(
                        task_type=task.type,
                        params=task.params,
                    )
                except errors.InvalidTaskParamsError as exc:
                    raise errors.InvalidOperationError(
                        "VIDEO_CUTTING task requires valid cutting params"
                    ) from exc
                await validate_cutting_task_params(
                    tx=tx.to_type(),
                    task_id=task_id,
                    task_repository=self.task_repository,
                    params=normalized_params,
                )
            obj = await self.task_repository.set_task_status(
                tx=tx.to_type(), obj=update_obj
            )
            await tx.commit()
        logger.info("Task marked ready")
        return obj
