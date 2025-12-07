import uuid
from typing import Protocol

from pglib.txmanager.proto import TransactionProto

from manager.application import dto
from manager.domain import models


class TaskRepositoryProto(Protocol):
    async def create(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task: ...

    async def get(self, tx: TransactionProto, id: uuid.UUID) -> models.Task: ...

    async def add_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile: ...
