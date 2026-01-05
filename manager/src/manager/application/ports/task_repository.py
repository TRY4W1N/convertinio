from typing import Protocol

from common.application import schemas
from common.domain import enums
from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models, types


class TaskRepositoryProto(Protocol):
    async def create_task(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task: ...

    async def get_task(self, tx: TransactionProto, id: types.TaskID) -> models.Task: ...

    async def set_task_status(
        self,
        tx: TransactionProto,
        obj: dto.TaskUpdateStatusDTO,
    ) -> dto.TaskStatusDTO: ...

    async def set_task_status_bulk(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusManyDTO
    ) -> None: ...

    async def create_task_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile: ...

    async def create_task_result(
        self, tx: TransactionProto, obj: dto.TaskResultCreateDTO
    ) -> models.TaskResult: ...

    async def list_task_ids_by_status(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[types.TaskID]: ...

    async def list_task_results(
        self, tx: TransactionProto, task_ids: list[types.TaskID]
    ) -> list[dto.TaskResultTelegramSendDTO]: ...

    async def set_task_results_status(
        self, tx: TransactionProto, obj: dto.TaskResultUpdateStatusDTO
    ) -> None: ...

    async def list_tasks_for_processing(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[schemas.TaskProcessingSchema]: ...
