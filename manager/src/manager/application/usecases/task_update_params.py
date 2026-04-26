from collections.abc import Mapping

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.application.usecases.task_params_validation import (
    normalize_task_params,
    validate_cutting_task_params,
)
from manager.domain import models, types

_TASK_PARAMS_MUTABLE_STATUSES = {
    enums.TaskStatus.CREATED,
    enums.TaskStatus.READY_TO_QUEUE,
}


class TaskUpdateParamsUsecase:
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
        params: Mapping[str, object],
        user_identity: models.UserIdentity,
    ) -> models.Task:
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(),
                user_identity=user_identity,
                task_id=task_id,
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(task_id)

            task = await self.task_repository.get_task(tx=tx.to_type(), id=task_id)
            if task.status not in _TASK_PARAMS_MUTABLE_STATUSES:
                raise errors.InvalidOperationError(
                    "task params can be updated only before the task is queued"
                )

            normalized_params = normalize_task_params(
                task_type=task.type,
                params=params,
            )
            if task.type == enums.TaskType.VIDEO_CUTTING:
                await validate_cutting_task_params(
                    tx=tx.to_type(),
                    task_id=task_id,
                    task_repository=self.task_repository,
                    params=normalized_params,
                )

            updated_task = await self.task_repository.update_task_params(
                tx=tx.to_type(),
                obj=dto.TaskUpdateParamsDTO(id=task_id, params=normalized_params),
            )
            await tx.commit()
            return updated_task
