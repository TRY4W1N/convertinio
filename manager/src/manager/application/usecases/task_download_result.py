import uuid
from dataclasses import dataclass

from pglib.txmanager.proto import TransactionManagerProto
from s3lib import FileDownloadStreamProto
from s3lib.exception import S3Error

from manager.application import errors, ports
from manager.application.usecases.base import BaseTaskResultAccessUsecase
from manager.domain import models, types


@dataclass(slots=True, frozen=True)
class TaskDownloadResultData:
    result: models.TaskResult
    stream: FileDownloadStreamProto
    filename: str


class TaskDownloadResultUsecase(BaseTaskResultAccessUsecase):
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        file_storage: ports.FileStorageProto,
    ) -> None:
        super().__init__(
            tm=tm,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )
        self.file_storage = file_storage

    async def execute(
        self,
        task_id: types.TaskID,
        result_id: uuid.UUID,
        user_identity: models.UserIdentity,
    ) -> TaskDownloadResultData:
        async with self.tm.begin() as tx:
            await self._ensure_owner_success_task(
                tx=tx,
                task_id=task_id,
                user_identity=user_identity,
            )
            result = await self.task_repository.get_task_result_by_id(
                tx=tx.to_type(),
                task_id=task_id,
                result_id=result_id,
            )

        try:
            stream = await self.file_storage.download_stream(result.path)
        except S3Error as exc:
            raise errors.ResultUnavailableError(str(exc)) from exc
        return TaskDownloadResultData(
            result=result,
            stream=stream,
            filename=result.filename,
        )
