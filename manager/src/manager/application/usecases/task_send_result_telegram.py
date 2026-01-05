from dataclasses import dataclass

from common.domain import enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.exception import S3Error

from manager.application import dto, errors, ports
from manager.domain.enums import TaskResultStatus

logger = get_logger()


@dataclass(slots=True, frozen=True)
class TaskSendResultTelegramResult:
    success_cnt: int
    failure_cnt: int


class TaskSendResultTelegramUsecase:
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

    async def execute(self) -> TaskSendResultTelegramResult:
        result_success: list[dto.TaskResultKeyDTO] = []
        result_failure: list[dto.TaskResultKeyDTO] = []
        async with self.tm.begin() as tx:
            task_ids = await self.task_repository.select_task_ids_by_status(
                tx=tx.to_type(), status=enums.TaskStatus.SUCCESS
            )
            if len(task_ids) == 0:
                logger.debug("Not found tasks with success status")
                return TaskSendResultTelegramResult(success_cnt=0, failure_cnt=0)

            results = await self.task_repository.select_task_results_for_tasks(
                tx=tx.to_type(), task_ids=task_ids
            )
            if len(results) == 0:
                logger.debug("Not found results for sending")
                return TaskSendResultTelegramResult(success_cnt=0, failure_cnt=0)

            for result in results:
                result_key = dto.TaskResultKeyDTO(
                    task_id=result.task_id,
                    path=result.path,
                )
                try:
                    telegram_identity = await (
                        self.telegram_identity_repository.get_by_user_id(
                            tx=tx.to_type(), user_id=result.user_id
                        )
                    )
                except errors.NotFoundError:
                    logger.warning(
                        "Result sending for non-telegram user is not implemented",
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                    )
                    result_failure.append(result_key)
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
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                    )
                    result_failure.append(result_key)
                    continue
                else:
                    logger.info(
                        "Success send result to user",
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                    )
                result_success.append(result_key)

            update_obj = dto.TaskResultUpdateStatusDTO(
                items=result_success,
                status=TaskResultStatus.SENT,
            )
            try:
                await self.task_repository.update_task_results_status(
                    tx=tx.to_type(), obj=update_obj
                )
                await tx.commit()
            except errors.TaskRepositoryError as e:
                logger.exception("Error on update result status: %s", e)
                raise

        return TaskSendResultTelegramResult(
            success_cnt=len(result_success), failure_cnt=len(result_failure)
        )

    @staticmethod
    def _extract_filename(path: str) -> str:
        name = path.rsplit("/", 1)[-1]
        return name or "result"
