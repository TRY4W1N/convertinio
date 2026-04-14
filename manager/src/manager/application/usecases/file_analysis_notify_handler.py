from common.application import schemas
from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, ports
from manager.domain import types

logger = get_logger()


class FileAnalysisNotifyHandleUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, obj: schemas.FileAnalysisNotifySchema) -> None:
        logger.debug(
            "Handle file analysis notify message",
            task_id=str(obj.task_id),
            file_id=str(obj.file_id),
            analysis_type=obj.analysis_type.value,
            status=obj.status.value,
        )
        async with self.tm.begin() as tx:
            task_file = await self.task_repository.get_task_file_by_task_and_file(
                tx=tx.to_type(),
                task_id=types.TaskID(obj.task_id),
                file_id=obj.file_id,
            )
            await self.task_repository.get_task_file_analysis(
                tx=tx.to_type(),
                task_file_id=task_file.id,
                analysis_type=obj.analysis_type,
            )
            await self.task_repository.update_task_file_analysis(
                tx=tx.to_type(),
                obj=dto.TaskFileAnalysisUpdateDTO(
                    task_file_id=task_file.id,
                    analysis_type=obj.analysis_type,
                    status=obj.status,
                    payload=(
                        obj.result
                        if obj.status == enums.FileAnalysisStatus.SUCCESS
                        else None
                    ),
                    error=obj.error,
                    msg=obj.msg,
                ),
            )
            await tx.commit()
