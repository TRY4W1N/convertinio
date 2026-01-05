from typing import Protocol

from common.application import schemas
from common.domain import enums
from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models, types


class TaskRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task: ...

    async def get(self, tx: TransactionProto, id: types.TaskID) -> models.Task: ...

    async def update_status(
        self,
        tx: TransactionProto,
        obj: dto.TaskUpdateStatusDTO,
    ) -> dto.TaskStatusDTO: ...

    async def update_status_many(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusManyDTO
    ) -> None: ...

    async def create_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile: ...

    async def create_result(
        self, tx: TransactionProto, obj: dto.TaskResultCreateDTO
    ) -> models.TaskResult: ...

    async def select_task_ids_by_status(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[types.TaskID]: ...

    async def select_task_results_for_tasks(
        self, tx: TransactionProto, task_ids: list[types.TaskID]
    ) -> list[dto.TaskResultTransferDTO]: ...

    async def update_task_results_status(
        self, tx: TransactionProto, obj: dto.TaskResultUpdateStatusDTO
    ) -> None: ...

    async def select_transfer(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[schemas.TaskTransferSchema]: ...
