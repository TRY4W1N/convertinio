import logging
import uuid

from common.application import schemas
from common.domain import enums
from s3lib.proto import S3StorageProto
from structlog import get_logger

from worker.application import ports
from worker.domain.dto.task_v2 import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
    TaskVideoJoiningParamsDTO,
)

logger: logging.Logger = get_logger()


class ProcessingUsecaseV2:
    def __init__(
        self,
        video_processor: ports.VideoProcessorProtoV2,
        task_notifier: ports.TaskNotifierProto,
        file_storage: S3StorageProto,
        upload_dir_name: str,
        upload_file_ttl: int,
    ) -> None:
        self.video_processor = video_processor
        self.task_notifier = task_notifier
        self.file_storage = file_storage
        self.upload_dir_name = upload_dir_name
        self.upload_file_ttl = upload_file_ttl

    async def process_subtitling(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileTransferSchema],
        params: TaskSubtitlingParamsDTO,
    ) -> None:
        logger.info(
            "Start processing subtitling task",
            extra={
                "task_id": str(task_id),
            },
        )
        try:
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.SUBTITLING,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            subtitle_file = self._get_file_by_type(files, enums.FileType.SUBTITLE)
            if video_file is None or subtitle_file is None:
                logger.error(
                    "Missing files for subtitling task",
                    extra={
                        "task_id": str(task_id),
                        "task_type": enums.TaskType.SUBTITLING.name,
                        "has_video": video_file is not None,
                        "has_subtitle": subtitle_file is not None,
                    },
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=enums.TaskType.SUBTITLING,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for subtitling task",
                    )
                )
                return
            video_bytes = await self.file_storage.download(video_file.path)
            subtitle_bytes = await self.file_storage.download(subtitle_file.path)
            result = self.video_processor.process_subtitling(
                task_id=task_id,
                video=video_bytes,
                srt=subtitle_bytes,
                params=params,
            )
            result_path = f"{self.upload_dir_name}/{task_id}/{uuid.uuid4()}"
            await self.file_storage.upload(
                path=result_path,
                content=result.content,
                ttl_seconds=self.upload_file_ttl,
                metadata={"file_type": enums.FileType.VIDEO.value},
            )
            logger.info(
                "Success processing subtitling task",
                extra={
                    "task_id": str(task_id),
                    "result_size": len(result.content),
                    "result_path": result_path,
                },
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.SUBTITLING,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskSubtitlingResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Subtitling processing failed",
                extra={"task_id": str(task_id)},
            )
            await self._notify_processing_error(task_id, enums.TaskType.SUBTITLING)

    async def process_compression(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileTransferSchema],
        params: TaskCompressionParamsDTO,
    ) -> None:
        try:
            logger.info(
                "Start processing compression task",
                extra={"task_id": str(task_id), "level": params.level.value},
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.COMPRESSION,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            if video_file is None:
                logger.error(
                    "Missing files for compression task",
                    extra={
                        "task_id": str(task_id),
                        "task_type": enums.TaskType.COMPRESSION.name,
                        "has_video": False,
                    },
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=enums.TaskType.COMPRESSION,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for compression task",
                    )
                )
                return
            video_bytes = await self.file_storage.download(video_file.path)
            result = self.video_processor.process_compression(
                task_id=task_id,
                video=video_bytes,
                params=params,
            )
            result_path = f"{self.upload_dir_name}/{task_id}/{uuid.uuid4()}"
            await self.file_storage.upload(
                path=result_path,
                content=result.content,
                ttl_seconds=self.upload_file_ttl,
                metadata={"file_type": enums.FileType.VIDEO.value},
            )
            logger.info(
                "Success processing compression task",
                extra={
                    "task_id": str(task_id),
                    "result_size": len(result.content),
                    "result_path": result_path,
                },
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.COMPRESSION,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskCompressionResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Compression processing failed",
                extra={"task_id": str(task_id)},
            )
            await self._notify_processing_error(task_id, enums.TaskType.COMPRESSION)

    async def process_convertation(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileTransferSchema],
        params: TaskConvertationParamsDTO,
    ) -> None:
        try:
            logger.info(
                "Start processing convertation task",
                extra={"task_id": str(task_id), "to_format": params.to_format.value},
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.CONVERTATION,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            if video_file is None:
                logger.error(
                    "Missing files for convertation task",
                    extra={
                        "task_id": str(task_id),
                        "task_type": enums.TaskType.CONVERTATION.name,
                        "has_video": False,
                    },
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=enums.TaskType.CONVERTATION,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for convertation task",
                    )
                )
                return
            video_bytes = await self.file_storage.download(video_file.path)
            result = self.video_processor.process_convertation(
                task_id=task_id,
                video=video_bytes,
                params=params,
            )
            result_path = f"{self.upload_dir_name}/{task_id}/{uuid.uuid4()}"
            await self.file_storage.upload(
                path=result_path,
                content=result.content,
                ttl_seconds=self.upload_file_ttl,
                metadata={"file_type": enums.FileType.VIDEO.value},
            )
            logger.info(
                "Success processing convertation task",
                extra={
                    "task_id": str(task_id),
                    "result_size": len(result.content),
                    "result_path": result_path,
                },
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=enums.TaskType.CONVERTATION,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskConvertationResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Convertation processing failed",
                extra={"task_id": str(task_id)},
            )
            await self._notify_processing_error(task_id, enums.TaskType.CONVERTATION)

    async def process_video_joining(
        self,
        task_id: uuid.UUID,
        params: TaskVideoJoiningParamsDTO,
    ) -> None:
        try:
            _ = params
            await self._notify_not_implemented(task_id, enums.TaskType.VIDEO_JOINING)
        except Exception:
            logger.exception(
                "Video joining processing failed",
                extra={"task_id": str(task_id)},
            )
            await self._notify_processing_error(task_id, enums.TaskType.VIDEO_JOINING)

    async def process_video_cutting(
        self,
        task_id: uuid.UUID,
        params: TaskVideoCuttingParamsDTO,
    ) -> None:
        try:
            _ = params
            await self._notify_not_implemented(task_id, enums.TaskType.VIDEO_CUTTING)
        except Exception:
            logger.exception(
                "Video cutting processing failed",
                extra={"task_id": str(task_id)},
            )
            await self._notify_processing_error(task_id, enums.TaskType.VIDEO_CUTTING)

    async def _notify_not_implemented(
        self,
        task_id: uuid.UUID,
        task_type: enums.TaskType,
    ) -> None:
        logger.error(
            "Task processing is not implemented",
            extra={"task_id": str(task_id), "task_type": task_type.name},
        )
        await self.task_notifier.notify(
            message=schemas.TaskNotifyResult(
                id=task_id,
                type=task_type,
                status=enums.TaskStatus.ERROR,
                msg="Task processing is not implemented",
            )
        )

    async def _notify_processing_error(
        self, task_id: uuid.UUID, task_type: enums.TaskType
    ) -> None:
        await self.task_notifier.notify(
            message=schemas.TaskNotifyResult(
                id=task_id,
                type=task_type,
                status=enums.TaskStatus.ERROR,
                msg="Task processing error",
            )
        )

    @staticmethod
    def _get_file_by_type(
        files: list[schemas.FileTransferSchema],
        file_type: enums.FileType,
    ) -> schemas.FileTransferSchema | None:
        for file in files:
            if file.typeof == file_type:
                return file
        return None
