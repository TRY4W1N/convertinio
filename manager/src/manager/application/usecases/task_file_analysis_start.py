import uuid
from dataclasses import dataclass

from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import models, types

logger = get_logger()


@dataclass(slots=True, frozen=True)
class TaskFileAnalysisStartResult:
    analysis: models.TaskFileAnalysis
    created: bool


class TaskFileAnalysisStartUsecase:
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
        analysis_type: enums.FileAnalysisType,
        user_identity: models.UserIdentity,
    ) -> TaskFileAnalysisStartResult:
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
            if task_file.typeof != enums.FileType.VIDEO:
                raise errors.AnalysisUnsupportedFileTypeError(
                    f"Unsupported file type for analysis: {task_file.typeof.value}"
                )

            analysis, created = await self.task_repository.create_task_file_analysis(
                tx=tx.to_type(),
                obj=dto.TaskFileAnalysisCreateDTO(
                    task_file_id=task_file.id,
                    analysis_type=analysis_type,
                ),
            )
            await tx.commit()

        logger.info(
            "Task file analysis requested",
            task_id=str(task_id),
            file_id=str(task_file.id),
            analysis_type=analysis_type.value,
            created=created,
        )
        return TaskFileAnalysisStartResult(analysis=analysis, created=created)
