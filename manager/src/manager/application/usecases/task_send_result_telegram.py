import uuid
from dataclasses import dataclass

from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto
from s3lib.exception import S3Error

from manager.application import dto, errors, ports
from manager.domain import enums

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
        result_success: list[uuid.UUID] = []
        result_failure: list[uuid.UUID] = []
        async with self.tm.begin() as tx:
            results = await self.task_repository.list_task_result_deliveries(
                tx=tx.to_type(),
                channel=enums.TaskResultDeliveryChannel.TELEGRAM,
                status=enums.TaskResultDeliveryStatus.PENDING,
            )
            if len(results) == 0:
                logger.debug("Not found results for sending")
                return TaskSendResultTelegramResult(success_cnt=0, failure_cnt=0)

            for result in results:
                try:
                    telegram_identity = await (
                        self.telegram_identity_repository.get_by_user_id(
                            tx=tx.to_type(), user_id=result.user_id
                        )
                    )
                except errors.NotFoundError:
                    logger.warning(
                        "Telegram identity not found for delivery",
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                        delivery_id=str(result.delivery_id),
                    )
                    result_failure.append(result.delivery_id)
                    continue
                try:
                    content = await self.file_storage.download(result.path)
                    filename = self._extract_filename(result.path)
                    await self.telegram_file_storage.upload(
                        chat_id=telegram_identity.telegram_user_id,
                        filename=filename,
                        content=content,
                        message="Задача была выполнена! 🚀",
                    )
                except (S3Error, errors.TelegramFileError, errors.NotFoundError) as e:
                    logger.exception(
                        "Error on send result to user: %s",
                        e,
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                        delivery_id=str(result.delivery_id),
                    )
                    result_failure.append(result.delivery_id)
                    continue
                else:
                    logger.info(
                        "Success send result to user",
                        task_id=str(result.task_id),
                        user_id=result.user_id,
                        file_path=result.path,
                        delivery_id=str(result.delivery_id),
                    )
                result_success.append(result.delivery_id)

            try:
                await self.task_repository.set_task_result_deliveries_status(
                    tx=tx.to_type(),
                    obj=dto.TaskResultDeliveryUpdateStatusDTO(
                        ids=result_success,
                        status=enums.TaskResultDeliveryStatus.SENT,
                    ),
                )
                await self.task_repository.set_task_result_deliveries_status(
                    tx=tx.to_type(),
                    obj=dto.TaskResultDeliveryUpdateStatusDTO(
                        ids=result_failure,
                        status=enums.TaskResultDeliveryStatus.FAILED,
                    ),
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
