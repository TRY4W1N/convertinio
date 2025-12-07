import logging

from pglib.txmanager.proto import TransactionManagerProto
from s3lib.proto import FileStream, S3StorageProto
from structlog import get_logger
from uuid_extensions import uuid7

from manager.application import dto, ports
from manager.domain import models

logger: logging.Logger = get_logger()


class TaskFileUploadUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: S3StorageProto,
        task_repository: ports.TaskRepositoryProto,
        file_dir_prefix: str,
        file_ttl_seconds: int,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.file_storage = file_storage
        self.file_dir_prefix = file_dir_prefix
        self.file_ttl_seconds = file_ttl_seconds

    async def execute(
        self, obj: dto.TaskFileCreateDTO, file: FileStream
    ) -> models.TaskFile:
        file_id = uuid7()
        file_path = f"{self.file_dir_prefix}/{file_id}"
        async with self.tm.begin() as tx:
            try:
                await self.file_storage.upload(
                    path=file_path,
                    content=file,
                    content_type=obj.content_type,
                    ttl_seconds=self.file_ttl_seconds,
                )
            except Exception as e:
                logger.exception("Error on add file to storage: %s", e)
                raise

            task_file_obj = dto.TaskFileCreateStorageDTO(
                id=file_id, task_id=obj.task_id, typeof=obj.typeof, path=file_path
            )
            try:
                task_file_model = await self.task_repository.add_file(
                    tx=tx.to_type(), obj=task_file_obj
                )
                await tx.commit()
            except Exception as e:
                logger.exception("Error on add file to task repository: %s", e)
                await self.file_storage.delete(path=file_path)
                raise
        return task_file_model
