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

    async def create_result_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateResultDTO
    ) -> models.TaskFile: ...

    async def select_result_transfer(
        self, tx: TransactionProto
    ) -> list[dto.TaskResultTransferDTO]: ...

    async def delete_result_files(
        self, tx: TransactionProto, task_ids: list[types.TaskID]
    ) -> None: ...

    async def select_transfer(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[schemas.TaskTransferSchema]: ...
