import asyncio
import uuid

from common.application import schemas
from common.domain import enums
from common.domain.dto import (
    TaskCompressionParamsDTO,
    TaskConvertationParamsDTO,
    TaskSubtitlingParamsDTO,
    TaskVideoCuttingParamsDTO,
    TaskVideoJoiningParamsDTO,
)
from logs import get_logger
from s3lib.proto import S3StorageProto

from worker.application import ports
from worker.domain.dto.task_v2 import VideoProcessingResultDTO

logger = get_logger()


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
        files: list[schemas.FileProcessingSchema],
        params: TaskSubtitlingParamsDTO,
    ) -> None:
        task_type = enums.TaskType.SUBTITLING
        logger.info(
            "Start processing task",
            task_id=str(task_id),
            task_type=task_type.name,
        )
        try:
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            subtitle_file = self._get_file_by_type(files, enums.FileType.SUBTITLE)
            if video_file is None or subtitle_file is None:
                logger.error(
                    "Missing required files",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    has_video=video_file is not None,
                    has_subtitle=subtitle_file is not None,
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for subtitling task",
                    )
                )
                return
            video_bytes = await self._download_input_file(task_id, task_type, video_file)
            subtitle_bytes = await self._download_input_file(
                task_id,
                task_type,
                subtitle_file,
            )
            logger.info(
                "Run video processor",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            result = await asyncio.to_thread(
                self.video_processor.process_subtitling,
                task_id=task_id,
                video=video_bytes,
                srt=subtitle_bytes,
                params=params,
            )
            logger.info(
                "Video processor finished",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_format=result.fmt.value,
            )
            result_path = await self._upload_video_result(task_id, task_type, result)
            logger.info(
                "Success processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_path=result_path,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskSubtitlingResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self._notify_processing_error(task_id, task_type)

    async def process_compression(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileProcessingSchema],
        params: TaskCompressionParamsDTO,
    ) -> None:
        task_type = enums.TaskType.COMPRESSION
        try:
            logger.info(
                "Start processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                level=params.level.value,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            if video_file is None:
                logger.error(
                    "Missing required files",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    has_video=False,
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for compression task",
                    )
                )
                return
            video_bytes = await self._download_input_file(task_id, task_type, video_file)
            logger.info(
                "Run video processor",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            result = await asyncio.to_thread(
                self.video_processor.process_compression,
                task_id=task_id,
                video=video_bytes,
                params=params,
            )
            logger.info(
                "Video processor finished",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_format=result.fmt.value,
            )
            result_path = await self._upload_video_result(task_id, task_type, result)
            logger.info(
                "Success processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_path=result_path,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskCompressionResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self._notify_processing_error(task_id, task_type)

    async def process_convertation(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileProcessingSchema],
        params: TaskConvertationParamsDTO,
    ) -> None:
        task_type = enums.TaskType.CONVERTATION
        try:
            logger.info(
                "Start processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                to_format=params.to_format.value,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            if video_file is None:
                logger.error(
                    "Missing required files",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    has_video=False,
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="Missing files for convertation task",
                    )
                )
                return
            video_bytes = await self._download_input_file(task_id, task_type, video_file)
            logger.info(
                "Run video processor",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            result = await asyncio.to_thread(
                self.video_processor.process_convertation,
                task_id=task_id,
                video=video_bytes,
                params=params,
            )
            logger.info(
                "Video processor finished",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_format=result.fmt.value,
            )
            result_path = await self._upload_video_result(task_id, task_type, result)
            logger.info(
                "Success processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_path=result_path,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskConvertationResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self._notify_processing_error(task_id, task_type)

    async def process_video_joining(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileProcessingSchema],
        params: TaskVideoJoiningParamsDTO,
    ) -> None:
        task_type = enums.TaskType.VIDEO_JOINING
        _ = params
        files = sorted(files, key=lambda x: x.created_at)
        try:
            logger.info(
                "Start processing task",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            if len(files) < 2:
                logger.error(
                    "Not enough files",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    files_count=len(files),
                )
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="At least two video files are required for joining task",
                    )
                )
                return
            for file in files:
                if not file.typeof == enums.FileType.VIDEO:
                    logger.error(
                        "File has wrong type",
                        file_id=file.id,
                        task_id=str(task_id),
                        task_type=task_type.name,
                    )
                    await self.task_notifier.notify(
                        message=schemas.TaskNotifyResult(
                            id=task_id,
                            type=task_type,
                            status=enums.TaskStatus.ERROR,
                            msg=f"{file} has wrong type",
                        )
                    )
                    return

            main_video = files[0]
            main_video_bytes = await self._download_input_file(
                task_id,
                task_type,
                main_video,
            )
            videos_for_join = files[1:]
            for index, video in enumerate(videos_for_join, start=1):
                video_join_bytes = await self._download_input_file(
                    task_id,
                    task_type,
                    video,
                )

                logger.info(
                    "Run video processor",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    join_step=index,
                    total_join_steps=len(videos_for_join),
                )
                result = await asyncio.to_thread(
                    self.video_processor.process_join,
                    task_id=task_id,
                    main_video_bytes=main_video_bytes,
                    join_video_bytes=video_join_bytes,
                )
                logger.info(
                    "Video processor finished",
                    task_id=str(task_id),
                    task_type=task_type.name,
                    join_step=index,
                    total_join_steps=len(videos_for_join),
                    result_size=len(result.content),
                    result_format=result.fmt.value,
                )
                main_video_bytes = result.content
            result_path = await self._upload_video_result(task_id, task_type, result)
            logger.info(
                "Success processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_path=result_path,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskVideoJoiningResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self._notify_processing_error(task_id, task_type)

    async def process_video_cutting(
        self,
        task_id: uuid.UUID,
        files: list[schemas.FileProcessingSchema],
        params: TaskVideoCuttingParamsDTO,
    ) -> None:
        task_type = enums.TaskType.VIDEO_CUTTING
        try:
            logger.info(
                "Start processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                start_seconds=params.start_seconds,
                end_seconds=params.end_seconds,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.PROCESSING,
                )
            )
            if len(files) != 1:
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="VIDEO_CUTTING task requires exactly one video file",
                    )
                )
                return
            video_file = self._get_file_by_type(files, enums.FileType.VIDEO)
            if video_file is None:
                await self.task_notifier.notify(
                    message=schemas.TaskNotifyResult(
                        id=task_id,
                        type=task_type,
                        status=enums.TaskStatus.ERROR,
                        msg="VIDEO_CUTTING task requires exactly one video file",
                    )
                )
                return

            video_bytes = await self._download_input_file(task_id, task_type, video_file)
            logger.info(
                "Run video processor",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            result = await asyncio.to_thread(
                self.video_processor.process_cutting,
                task_id=task_id,
                video=video_bytes,
                params=params,
            )
            logger.info(
                "Video processor finished",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_format=result.fmt.value,
            )
            result_path = await self._upload_video_result(task_id, task_type, result)
            logger.info(
                "Success processing task",
                task_id=str(task_id),
                task_type=task_type.name,
                result_size=len(result.content),
                result_path=result_path,
            )
            await self.task_notifier.notify(
                message=schemas.TaskNotifyResult(
                    id=task_id,
                    type=task_type,
                    status=enums.TaskStatus.SUCCESS,
                    result=schemas.TaskVideoCuttingResultSchema(video_path=result_path),
                )
            )
        except Exception:
            logger.exception(
                "Processing failed",
                task_id=str(task_id),
                task_type=task_type.name,
            )
            await self._notify_processing_error(task_id, task_type)

    async def _download_input_file(
        self,
        task_id: uuid.UUID,
        task_type: enums.TaskType,
        file: schemas.FileProcessingSchema,
    ) -> bytes:
        logger.info(
            "Download input file",
            task_id=str(task_id),
            task_type=task_type.name,
            file_id=str(file.id),
            file_type=file.typeof.value,
            file_path=file.path,
        )
        try:
            content = await self.file_storage.download(file.path)
        except Exception:
            logger.exception(
                "Download input file failed",
                task_id=str(task_id),
                task_type=task_type.name,
                file_id=str(file.id),
                file_type=file.typeof.value,
                file_path=file.path,
            )
            raise
        logger.info(
            "Downloaded input file",
            task_id=str(task_id),
            task_type=task_type.name,
            file_id=str(file.id),
            file_type=file.typeof.value,
            file_path=file.path,
            file_size=len(content),
        )
        return content

    async def _upload_video_result(
        self,
        task_id: uuid.UUID,
        task_type: enums.TaskType,
        result: VideoProcessingResultDTO,
    ) -> str:
        result_path = (
            f"{self.upload_dir_name}/{task_id}/{uuid.uuid4()}.{result.fmt.value}"
        )
        result_size = len(result.content)
        logger.info(
            "Upload processing result",
            task_id=str(task_id),
            task_type=task_type.name,
            result_path=result_path,
            result_size=result_size,
            result_format=result.fmt.value,
            ttl_seconds=self.upload_file_ttl,
        )
        try:
            await self.file_storage.upload(
                path=result_path,
                content=result.content,
                ttl_seconds=self.upload_file_ttl,
                metadata={"file_type": enums.FileType.VIDEO.value},
            )
        except asyncio.CancelledError:
            logger.exception(
                "Upload processing result cancelled",
                task_id=str(task_id),
                task_type=task_type.name,
                result_path=result_path,
                result_size=result_size,
                result_format=result.fmt.value,
                ttl_seconds=self.upload_file_ttl,
            )
            raise
        except Exception:
            logger.exception(
                "Upload processing result failed",
                task_id=str(task_id),
                task_type=task_type.name,
                result_path=result_path,
                result_size=result_size,
                result_format=result.fmt.value,
                ttl_seconds=self.upload_file_ttl,
            )
            raise

        logger.info(
            "Uploaded processing result",
            task_id=str(task_id),
            task_type=task_type.name,
            result_path=result_path,
            result_size=result_size,
            result_format=result.fmt.value,
            ttl_seconds=self.upload_file_ttl,
        )
        return result_path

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

    async def notify_invalid_task_params(
        self,
        task_id: uuid.UUID,
        task_type: enums.TaskType,
        msg: str,
    ) -> None:
        logger.error(
            "Invalid task params",
            task_id=str(task_id),
            task_type=task_type.name,
            msg=msg,
        )
        await self.task_notifier.notify(
            message=schemas.TaskNotifyResult(
                id=task_id,
                type=task_type,
                status=enums.TaskStatus.ERROR,
                msg=msg,
            )
        )

    @staticmethod
    def _get_file_by_type(
        files: list[schemas.FileProcessingSchema],
        file_type: enums.FileType,
    ) -> schemas.FileProcessingSchema | None:
        for file in files:
            if file.typeof == file_type:
                return file
        return None
