from common.application import schemas
from common.domain import enums as common_enums
from logs import get_logger
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import dto, errors, ports
from manager.domain import enums, types

logger = get_logger()


class TaskNotifyHandleUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository
        self.telegram_identity_repository = telegram_identity_repository

    async def execute(self, obj: schemas.TaskNotifyResult) -> None:
        logger.debug(
            "Handle notify message",
            task_id=str(obj.id),
            status=obj.status.name,
            error=obj.error,
            msg=obj.msg,
        )
        update_obj = dto.TaskUpdateStatusDTO(
            id=types.TaskID(obj.id),
            status=obj.status,
            error=obj.error,
            msg=obj.msg,
        )
        result_path = self._extract_result_path(obj.result)

        async with self.tm.begin() as tx:
            update_result = await self.task_repository.set_task_status(
                tx=tx.to_type(), obj=update_obj
            )
            if result_path is not None:
                task_result = await self.task_repository.create_task_result(
                    tx=tx.to_type(),
                    obj=dto.TaskResultCreateDTO(
                        task_id=types.TaskID(obj.id),
                        path=result_path,
                    ),
                )
                try:
                    await self.telegram_identity_repository.get_by_user_id(
                        tx=tx.to_type(),
                        user_id=update_result.user_id,
                    )
                except errors.NotFoundError:
                    pass
                else:
                    await self.task_repository.create_task_result_delivery(
                        tx=tx.to_type(),
                        obj=dto.TaskResultDeliveryCreateDTO(
                            task_result_id=task_result.id,
                            channel=enums.TaskResultDeliveryChannel.TELEGRAM,
                        ),
                    )
            await tx.commit()

        if update_result.status == common_enums.TaskStatus.ERROR:
            logger.error(
                "Handle task error: %s",
                obj.msg,
                task_id=str(update_result.id),
                status=update_result.status.name,
                error=obj.error,
                msg=obj.msg,
            )
            return
        logger.info(
            "Task update status",
            task_id=str(update_result.id),
            status=update_result.status.name,
        )

    @staticmethod
    def _extract_result_path(
        result: schemas.TaskNotifyResultUnion | None,
    ) -> str | None:
        if result is None:
            return None
        return result.video_path
