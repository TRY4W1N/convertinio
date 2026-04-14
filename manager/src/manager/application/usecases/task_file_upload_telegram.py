from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, ports
from manager.application.usecases.base import BaseTaskFileUploadUsecase
from manager.domain import models

logger = get_logger()


class TaskFileUploadTelegramUsecase(BaseTaskFileUploadUsecase):
    def __init__(
        self,
        tm: TransactionManagerProto,
        file_storage: ports.FileStorageProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        telegram_file_storage: ports.TelegramFileStorageProto,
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
        self.telegram_file_storage = telegram_file_storage

    async def execute(
        self,
        obj: dto.TaskFileUploadTelegramDTO,
        user_identity: models.UserIdentity,
    ) -> list[models.TaskFile]:
        async with self.tm.begin() as tx:
            task = await self._ensure_task_is_uploadable(
                tx=tx,
                task_id=obj.task_id,
                user_identity=user_identity,
            )
        results: list[models.TaskFile] = []
        for item in obj.files:
            content = await self.telegram_file_storage.download(file_id=item.file_id)
            async with self.tm.begin() as tx:
                await self._ensure_file_can_be_uploaded(
                    tx=tx,
                    task=task,
                    typeof=item.typeof,
                )
                task_file = await self._upload_and_store_file(
                    tx=tx,
                    task_id=obj.task_id,
                    typeof=item.typeof,
                    content=content,
                    filename=item.filename,
                )
            results.append(task_file)
        logger.info(
            "Task telegram files uploaded",
            file_count=len(results),
        )
        return results
