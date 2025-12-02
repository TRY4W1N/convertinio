from datetime import datetime

from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto
from manager.domain import models


class TaskRepositoryPostgres:
    async def create(self, tx: TransactionProto, obj: dto.TaskCreateDTO) -> models.Task:
        # TODO
        return models.Task(
            id=uuid7(),
            user_id=obj.user_id,
            type=obj.type,
            params=obj.params,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )

    async def add_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateDTO
    ) -> models.TaskFile:
        # TODO
        return models.TaskFile(
            id=obj.id,
            task_id=obj.task_id,
            typeof=obj.typeof,
            path=obj.path,
            created_at=datetime.now(),
            updated_at=datetime.now(),
        )
