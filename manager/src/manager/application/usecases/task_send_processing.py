import logging
from dataclasses import dataclass

from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto
from structlog import get_logger

from manager.application import dto, errors, ports
from manager.domain import types

logger: logging.Logger = get_logger()


@dataclass(slots=True, frozen=True)
class TaskSendProcessingResult:
    success_cnt: int
    failure_cnt: int


class TaskSendProcessingUsecase:
    def __init__(
        self,
        tm: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        task_publisher: ports.TaskPublisherProto,
    ) -> None:
        self.tm = tm
        self.task_publisher = task_publisher
        self.task_repository = task_repository

    async def execute(self) -> TaskSendProcessingResult:
        task_failure: list[types.TaskID] = []
        task_success: list[types.TaskID] = []
        async with self.tm.begin() as tx:
            tasks = await self.task_repository.select_transfer(
                tx=tx.to_type(), status=enums.TaskStatus.READY_TO_QUEUE
            )

            if len(tasks) == 0:
                logger.debug("Not found tasks for processing")
                return TaskSendProcessingResult(success_cnt=0, failure_cnt=0)

            for task in tasks:
                try:
                    await self.task_publisher.publish(message=task)
                except errors.TaskPublisherError as e:
                    logger.exception(
                        "Error on send task to processing: %s",
                        e,
                        extra={"task_id": task.id},
                    )
                    task_failure.append(types.TaskID(task.id))
                    continue
                else:
                    logger.info(
                        "Success send task to processing",
                        extra={"task_id": task.id, "file_count": len(task.files)},
                    )
                task_success.append(types.TaskID(task.id))

            update_failure_obj = dto.TaskUpdateStatusManyDTO(
                ids=task_failure,
                status=enums.TaskStatus.ERROR,
                error="Failure send to worker",
            )
            update_success_obj = dto.TaskUpdateStatusManyDTO(
                ids=task_success,
                status=enums.TaskStatus.IN_QUEUE,
            )
            try:
                await self.task_repository.update_status_many(
                    tx=tx.to_type(), obj=update_failure_obj
                )
                await self.task_repository.update_status_many(
                    tx=tx.to_type(), obj=update_success_obj
                )
                await tx.commit()
            except errors.TaskRepositoryError as e:
                logger.exception(
                    "Error on update tasks status after sending to processing: %s",
                    e,
                )
                raise

        return TaskSendProcessingResult(
            success_cnt=len(task_success), failure_cnt=len(task_failure)
        )
