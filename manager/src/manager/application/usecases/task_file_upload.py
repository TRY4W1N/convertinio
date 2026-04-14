from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.proto import FileStream

from manager.application import dto, ports
from manager.application.usecases.base import BaseTaskFileUploadUsecase
from manager.domain import models

logger = get_logger()


class TaskFileUploadUsecase(BaseTaskFileUploadUsecase):
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: ports.FileStorageProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        upload_dir_name: str,
        upload_file_ttl: int,
    ) -> None:
        super().__init__(
            tm=tm,
            file_storage=file_storage,
            task_repository=task_repository,
            authorization_service=authorization_service,
            upload_dir_name=upload_dir_name,
            upload_file_ttl=upload_file_ttl,
        )

    async def execute(
        self,
        obj: dto.TaskFileCreateDTO,
        file: FileStream,
        user_identity: models.UserIdentity,
    ) -> models.TaskFile:
        async with self.tm.begin() as tx:
            task = await self._ensure_task_is_uploadable(
                tx=tx,
                task_id=obj.task_id,
                user_identity=user_identity,
            )
            await self._ensure_file_can_be_uploaded(
                tx=tx,
                task=task,
                typeof=obj.typeof,
            )
            task_file_model = await self._upload_and_store_file(
                tx=tx,
                task_id=obj.task_id,
                typeof=obj.typeof,
                content=file,
                filename=obj.filename,
            )
            logger.info(
                "Task file uploaded",
                file_id=str(task_file_model.id),
                file_type=task_file_model.typeof.value,
            )
            return task_file_model
