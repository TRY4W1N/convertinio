import logging

from common.application import schemas
from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto
from structlog import get_logger

from manager.application import dto, ports
from manager.domain import types

logger: logging.Logger = get_logger()


class TaskNotifyHandleUsecase:
    def __init__(
        self, tm: TransactionManagerProto, task_repository: ports.TaskRepositoryProto
    ) -> None:
        self.tm = tm
        self.task_repository = task_repository

    async def execute(self, obj: schemas.TaskNotifyResult) -> None:
        logger.debug(
            "Handle notify message",
            extra={
                "task_id": obj.id,
                "status": obj.status.name,
                "error": obj.error,
                "msg": obj.msg,
            },
        )
        update_obj = dto.TaskUpdateStatusDTO(
            id=types.TaskID(obj.id),
            status=obj.status,
            error=obj.error,
            msg=obj.msg,
        )
        result_path = self._extract_result_path(obj.result)

        async with self.tm.begin() as tx:
            update_result = await self.task_repository.update_status(
                tx=tx.to_type(), obj=update_obj
            )
            if result_path is not None:
                await self.task_repository.create_result_file(
                    tx=tx.to_type(),
                    obj=dto.TaskFileCreateResultDTO(
                        task_id=types.TaskID(obj.id),
                        path=result_path,
                    ),
                )
            await tx.commit()

        if update_result.status == enums.TaskStatus.ERROR:
            logger.error(
                "Handle task error: %s",
                obj.msg,
                extra={
                    "task_id": update_result.id,
                    "status": update_result.status.name,
                    "error": obj.error,
                    "msg": obj.msg,
                },
            )
            return
        logger.info(
            "Task update status",
            extra={"task_id": update_result.id, "status": update_result.status.name},
        )

    @staticmethod
    def _extract_result_path(
        result: schemas.TaskNotifyResultUnion | None,
    ) -> str | None:
        if result is None:
            return None
        return result.video_path
