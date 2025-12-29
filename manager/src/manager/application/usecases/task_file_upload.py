import logging

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.exception import S3Error
from s3lib.proto import FileStream, S3StorageProto
from structlog import get_logger
from uuid_extensions import uuid7

from manager.application import dto, errors, ports
from manager.domain import models

logger: logging.Logger = get_logger()


class TaskFileUploadUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: S3StorageProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        upload_dir_name: str,
        upload_file_ttl: int,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.file_storage = file_storage
        self.authorization_service = authorization_service
        self.upload_dir_name = upload_dir_name
        self.upload_file_ttl = upload_file_ttl

    async def execute(
        self,
        obj: dto.TaskFileCreateDTO,
        file: FileStream,
        user_identity: models.UserIdentity,
    ) -> models.TaskFile:
        file_id = uuid7()
        file_path = f"{self.upload_dir_name}/{obj.task_id}/{file_id}"
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(), user_identity=user_identity, task_id=obj.task_id
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(obj.task_id)
            task_model = await self.task_repository.get(tx=tx.to_type(), id=obj.task_id)
            if task_model.status != enums.TaskStatus.CREATED:
                raise errors.InvalidOperationError("task status must be `CREATED`")

            try:
                await self.file_storage.upload(
                    path=file_path,
                    content=file,
                    ttl_seconds=self.upload_file_ttl,
                )
            except S3Error as e:
                logger.exception(
                    "Error on add file to storage: %s",
                    e,
                    extra={
                        "task_id": obj.task_id,
                        "task_file_path": file_path,
                    },
                )
                raise

            task_file_obj = dto.TaskFileCreateStorageDTO(
                id=file_id, task_id=obj.task_id, typeof=obj.typeof, path=file_path
            )
            try:
                task_file_model = await self.task_repository.create_file(
                    tx=tx.to_type(), obj=task_file_obj
                )
                await tx.commit()
            except errors.TaskRepositoryError as repository_err:
                logger.exception(
                    "Error on add file to task repository: %s",
                    repository_err,
                    extra={
                        "task_id": obj.task_id,
                        "task_file_path": file_path,
                    },
                )
                try:
                    await self.file_storage.delete(file_path)
                except S3Error as storage_err:
                    logger.exception(
                        "Error on delete file on storage, compensating action: %s",
                        storage_err,
                        extra={
                            "task_id": obj.task_id,
                            "task_file_path": file_path,
                        },
                    )
                raise repository_err
        return task_file_model
