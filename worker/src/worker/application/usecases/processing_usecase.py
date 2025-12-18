import logging

from common.application import schemas
from common.domain import enums
from s3lib.proto import S3StorageProto
from structlog import get_logger

from worker.src.worker.application import ports

logger: logging.Logger = get_logger()


class ProcessingUsecase:
    def __init__(
        self,
        video_processor: ports.VideoProcessorProto,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
    ) -> None:
        self.video_processor = video_processor
        self.task_notifier = task_notifier
        self.file_storage = file_storage

    async def execute(self, obj: schemas.TaskTransferSchema) -> None:
        logger.info(
            "Processing usecase call!",
            extra={"task_id": str(obj.id), "type": obj.type.name, "params": obj.params},
        )
        await self.task_notifier.notify(
            message=schemas.TaskStatusSchema(id=obj.id, status=enums.TaskStatus.SUCCESS)
        )
