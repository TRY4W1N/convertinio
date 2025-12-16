import logging

from common.application import dto as common_dto
from s3lib.proto import S3StorageProto
from structlog import get_logger

from worker.application import ports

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

    async def execute(self, obj: common_dto.TaskTransferSchema) -> None:
        logger.info(
            "Processing usecase call!",
            extra={"task_id": str(obj.id), "type": obj.type.name, "params": obj.params},
        )
