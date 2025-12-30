import logging

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.exception import S3Error
from s3lib.proto import S3StorageProto
from structlog import get_logger
from uuid_extensions import uuid7

from manager.application import dto, errors, ports
from manager.domain import models, types

logger: logging.Logger = get_logger()


class TaskFileUploadTelegramUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: S3StorageProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        telegram_file_storage: ports.TelegramFileStorageProto,
        upload_dir_name: str,
        upload_file_ttl: int,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.file_storage = file_storage
        self.authorization_service = authorization_service
        self.telegram_file_storage = telegram_file_storage
        self.upload_dir_name = upload_dir_name
        self.upload_file_ttl = upload_file_ttl

    async def execute(
        self,
        obj: dto.TaskFileUploadTelegramDTO,
        user_identity: models.UserIdentity,
    ) -> list[models.TaskFile]:
        await self._ensure_task_is_uploadable(
            task_id=obj.task_id,
            user_identity=user_identity,
        )
        results: list[models.TaskFile] = []
        for item in obj.files:
            content = await self.telegram_file_storage.download(file_id=item.file_id)
            task_file = await self._store_file(
                task_id=obj.task_id,
                typeof=item.typeof,
                content=content,
            )
            results.append(task_file)
        return results

    async def _ensure_task_is_uploadable(
        self, task_id: types.TaskID, user_identity: models.UserIdentity
    ) -> None:
        async with self.tm.begin() as tx:
            is_owner = await self.authorization_service.is_owner_task(
                tx=tx.to_type(), user_identity=user_identity, task_id=task_id
            )
            if not is_owner:
                raise errors.NotFoundError.from_id(task_id)
            task_model = await self.task_repository.get(tx=tx.to_type(), id=task_id)
            if task_model.status != enums.TaskStatus.CREATED:
                raise errors.InvalidOperationError("task status must be `CREATED`")

    async def _store_file(
        self,
        task_id: types.TaskID,
        typeof: enums.FileType,
        content: bytes,
    ) -> models.TaskFile:
        file_id = uuid7()
        file_path = f"{self.upload_dir_name}/{task_id}/{file_id}"
        async with self.tm.begin() as tx:
            try:
                await self.file_storage.upload(
                    path=file_path,
                    content=content,
                    ttl_seconds=self.upload_file_ttl,
                )
            except S3Error as exc:
                logger.exception(
                    "Error on add telegram file to storage: %s",
                    exc,
                    extra={
                        "task_id": task_id,
                        "task_file_path": file_path,
                    },
                )
                raise

            task_file_obj = dto.TaskFileCreateStorageDTO(
                id=file_id, task_id=task_id, typeof=typeof, path=file_path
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
                        "task_id": task_id,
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
                            "task_id": task_id,
                            "task_file_path": file_path,
                        },
                    )
                raise repository_err
        return task_file_model
