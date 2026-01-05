from common.application import schemas
from common.domain import enums
from logs import get_logger
from s3lib.proto import S3StorageProto

from worker.application import ports

logger = get_logger()


class ProcessingUsecaseV1:
    def __init__(
        self,
        video_processor: ports.VideoProcessorProtoV1,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
    ) -> None:
        self.video_processor = video_processor
        self.task_notifier = task_notifier
        self.file_storage = file_storage

    async def execute(self, obj: schemas.TaskProcessingSchema) -> None:
        logger.info(
            "Processing usecase call!",
            task_id=str(obj.id),
            type=obj.type.name,
            params=obj.params,
        )
        await self.task_notifier.notify(
            message=schemas.TaskNotifyResult(
                id=obj.id,
                type=obj.type,
                status=enums.TaskStatus.SUCCESS,
            )
        )
