from dataclasses import dataclass

from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports

logger = get_logger()

_ERROR_CODE_ANALYSIS_PUBLISH_FAILED = "analysis_publish_failed"


@dataclass(slots=True, frozen=True)
class FileAnalysisSendProcessingResult:
    success_cnt: int
    failure_cnt: int


class FileAnalysisSendProcessingUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_analysis_publisher: ports.FileAnalysisPublisherProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.file_analysis_publisher = file_analysis_publisher

    async def execute(self) -> FileAnalysisSendProcessingResult:
        success_cnt = 0
        failure_cnt = 0
        async with self.tm.begin() as tx:
            analyses = await self.task_repository.list_task_file_analyses_for_processing(
                tx=tx.to_type(),
                status=enums.FileAnalysisStatus.READY_TO_QUEUE,
            )
            if len(analyses) == 0:
                logger.debug("Not found task file analyses for processing")
                return FileAnalysisSendProcessingResult(success_cnt=0, failure_cnt=0)

            for item in analyses:
                try:
                    await self.file_analysis_publisher.publish(message=item)
                except errors.TaskPublisherError as e:
                    failure_cnt += 1
                    logger.exception(
                        "Error on send file analysis to processing: %s",
                        e,
                        task_id=str(item.task_id),
                        file_id=str(item.file_id),
                        analysis_type=item.analysis_type.value,
                    )
                    await self.task_repository.update_task_file_analysis(
                        tx=tx.to_type(),
                        obj=dto.TaskFileAnalysisUpdateDTO(
                            task_file_id=item.file_id,
                            analysis_type=item.analysis_type,
                            status=enums.FileAnalysisStatus.ERROR,
                            error=_ERROR_CODE_ANALYSIS_PUBLISH_FAILED,
                            msg="Failure send file analysis to worker",
                        ),
                    )
                    continue

                success_cnt += 1
                await self.task_repository.update_task_file_analysis(
                    tx=tx.to_type(),
                    obj=dto.TaskFileAnalysisUpdateDTO(
                        task_file_id=item.file_id,
                        analysis_type=item.analysis_type,
                        status=enums.FileAnalysisStatus.IN_QUEUE,
                    ),
                )

            await tx.commit()

        return FileAnalysisSendProcessingResult(
            success_cnt=success_cnt,
            failure_cnt=failure_cnt,
        )
