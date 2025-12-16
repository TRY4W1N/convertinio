import uuid
from typing import Protocol

from common.application import dto as common_dto
from common.domain import enums
from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models


class TaskRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task: ...

    async def get(self, tx: TransactionProto, id: uuid.UUID) -> models.Task: ...

    async def update_status(
        self, tx: TransactionProto, id: uuid.UUID, status: enums.TaskStatus
    ) -> dto.TaskStatusDTO: ...

    async def update_status_many(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusManyDTO
    ) -> None: ...

    async def create_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile: ...

    async def select_transfer(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[common_dto.TaskTransferSchema]: ...
