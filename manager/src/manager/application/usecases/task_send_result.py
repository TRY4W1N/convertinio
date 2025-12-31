import logging
from dataclasses import dataclass

from pglib.txmanager.proto import TransactionManagerProto
from s3lib.exception import S3Error
from structlog import get_logger

from manager.application import errors, ports
from manager.domain import types

logger: logging.Logger = get_logger()


@dataclass(slots=True, frozen=True)
class TaskSendResultResult:
    success_cnt: int
    failure_cnt: int


class TaskSendResultUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_storage: ports.FileStorageProto,
        telegram_file_storage: ports.TelegramFileStorageProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.file_storage = file_storage
        self.telegram_file_storage = telegram_file_storage
        self.telegram_identity_repository = telegram_identity_repository

    async def execute(self) -> TaskSendResultResult:
        result_success: list[types.TaskID] = []
        result_failure: list[types.TaskID] = []
        async with self.tm.begin() as tx:
            results = await self.task_repository.select_result_transfer(tx=tx.to_type())
            if len(results) == 0:
                logger.debug("Not found results for sending")
                return TaskSendResultResult(success_cnt=0, failure_cnt=0)

            for result in results:
                try:
                    telegram_identity = await (
                        self.telegram_identity_repository.get_by_user_id(
                            tx=tx.to_type(), user_id=result.user_id
                        )
                    )
                except errors.NotFoundError:
                    logger.warning(
                        "Result sending for non-telegram user is not implemented",
                        extra={
                            "task_id": result.task_id,
                            "user_id": result.user_id,
                            "file_path": result.path,
                        },
                    )
                    result_failure.append(result.task_id)
                    continue
                try:
                    content = await self.file_storage.download(result.path)
                    filename = self._extract_filename(result.path)
                    await self.telegram_file_storage.upload(
                        chat_id=telegram_identity.telegram_user_id,
                        filename=filename,
                        content=content,
                        message="Ваш задача была выполнена! 🚀",
                    )
                except (S3Error, errors.TelegramFileError, errors.NotFoundError) as e:
                    logger.exception(
                        "Error on send result to user: %s",
                        e,
                        extra={
                            "task_id": result.task_id,
                            "user_id": result.user_id,
                            "file_path": result.path,
                        },
                    )
                    result_failure.append(result.task_id)
                    continue
                else:
                    logger.info(
                        "Success send result to user",
                        extra={
                            "task_id": result.task_id,
                            "user_id": result.user_id,
                            "file_path": result.path,
                        },
                    )
                result_success.append(result.task_id)

            try:
                await self.task_repository.delete_result_files(
                    tx=tx.to_type(), task_ids=result_success
                )
                await tx.commit()
            except errors.TaskRepositoryError as e:
                logger.exception("Error on delete sent results: %s", e)
                raise

        return TaskSendResultResult(
            success_cnt=len(result_success), failure_cnt=len(result_failure)
        )

    @staticmethod
    def _extract_filename(path: str) -> str:
        name = path.rsplit("/", 1)[-1]
        return name or "result"
