from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto, _Transaction
from s3lib.exception import S3Error
from s3lib.proto import FileStream
from uuid_extensions import uuid7

from manager.application import dto, errors, ports
from manager.domain import models, types

logger = get_logger()


class BaseTaskFileUploadUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: ports.FileStorageProto,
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

    async def _ensure_task_is_uploadable(
        self,
        tx: _Transaction,
        task_id: types.TaskID,
        user_identity: models.UserIdentity,
    ) -> models.Task:
        is_owner = await self.authorization_service.is_owner_task(
            tx=tx.to_type(), user_identity=user_identity, task_id=task_id
        )
        if not is_owner:
            raise errors.NotFoundError.from_id(task_id)
        task_model = await self.task_repository.get_task(tx=tx.to_type(), id=task_id)
        if task_model.status != enums.TaskStatus.CREATED:
            raise errors.InvalidOperationError("task status must be `CREATED`")
        return task_model

    async def _ensure_file_can_be_uploaded(
        self,
        tx: _Transaction,
        task: models.Task,
        typeof: enums.FileType,
    ) -> None:
        if task.type != enums.TaskType.VIDEO_CUTTING:
            return
        if typeof != enums.FileType.VIDEO:
            raise errors.InvalidOperationError(
                "VIDEO_CUTTING task accepts only one video file"
            )
        existing_files = await self.task_repository.list_task_files_by_task(
            tx=tx.to_type(),
            task_id=task.id,
        )
        if existing_files:
            raise errors.InvalidOperationError(
                "VIDEO_CUTTING task accepts only one video file"
            )

    async def _upload_and_store_file(
        self,
        tx: _Transaction,
        task_id: types.TaskID,
        typeof: enums.FileType,
        content: bytes | FileStream,
        filename: str | None,
    ) -> models.TaskFile:
        file_id = uuid7()
        file_path = f"{self.upload_dir_name}/{task_id}/{file_id}"
        stored_filename = self._normalize_filename(filename, fallback=str(file_id))
        try:
            await self.file_storage.upload(
                path=file_path,
                content=content,
                metadata=dto.FileUploadMetadataDTO(
                    file_type=typeof,
                    ttl_seconds=self.upload_file_ttl,
                ),
            )
        except S3Error as exc:
            logger.exception(
                "Error on add file to storage: %s",
                exc,
                task_id=str(task_id),
                task_file_path=file_path,
            )
            raise

        task_file_obj = dto.TaskFileCreateStorageDTO(
            id=file_id,
            task_id=task_id,
            typeof=typeof,
            path=file_path,
            filename=stored_filename,
        )
        try:
            task_file_model = await self.task_repository.create_task_file(
                tx=tx.to_type(), obj=task_file_obj
            )
            await tx.commit()
        except errors.TaskRepositoryError as repository_err:
            logger.exception(
                "Error on add file to task repository: %s",
                repository_err,
                task_id=str(task_id),
                task_file_path=file_path,
            )
            try:
                await self.file_storage.delete(file_path)
            except S3Error as storage_err:
                logger.exception(
                    "Error on delete file on storage, compensating action: %s",
                    storage_err,
                    task_id=str(task_id),
                    task_file_path=file_path,
                )
            raise repository_err
        return task_file_model

    @staticmethod
    def _normalize_filename(filename: str | None, fallback: str) -> str:
        if filename is None:
            return fallback

        normalized = filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
        return normalized or fallback
