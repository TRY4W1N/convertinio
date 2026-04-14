import uuid

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import errors, ports
from manager.domain import models, types


class TaskFileAnalysisGetUsecase:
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
        file_id: uuid.UUID,
        user_identity: models.UserIdentity,
    ) -> models.TaskFileAnalysis:
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(),
                user_identity=user_identity,
                task_id=task_id,
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(task_id)

            task_file = await self.task_repository.get_task_file_by_task_and_file(
                tx=tx.to_type(),
                task_id=task_id,
                file_id=file_id,
            )
            return await self.task_repository.get_task_file_analysis(
                tx=tx.to_type(),
                task_file_id=task_file.id,
                analysis_type=enums.FileAnalysisType.MEDIA_INFO,
            )
