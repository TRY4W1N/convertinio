import uuid

from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import enums, models


class TaskRepositoryPostgres:
    async def create(self, tx: TransactionProto, obj: dto.TaskCreateDTO) -> models.Task:
        query = """
        INSERT INTO tasks (
            id, user_id, type, params, status
        )
        VALUES (
            $1, $2, $3, $4, $5
        )
        RETURNING id, user_id, type, params, status, error, msg, created_at, updated_at
        """
        task_id = uuid7()
        try:
            result = await tx.fetch_row_one(
                query,
                task_id,
                obj.user_id,
                obj.type.value,
                obj.params,
                enums.TaskStatus.CREATED.value,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task create error: {e}") from e

        return models.Task(
            id=result.get("id"),
            user_id=result.get("user_id"),
            type=enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=enums.TaskStatus[result.get("status")],
            error=result.get("error"),
            msg=result.get("msg"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get(self, tx: TransactionProto, id: uuid.UUID) -> models.Task:
        query = """
        SELECT
            id, user_id, type, params, status, error, msg, created_at, updated_at
        FROM tasks WHERE id = $1
        """
        try:
            result = await tx.fetch_row_one(query, id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(id) from e

        return models.Task(
            id=result.get("id"),
            user_id=result.get("user_id"),
            type=enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=enums.TaskStatus[result.get("status")],
            error=result.get("error"),
            msg=result.get("msg"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def add_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateStorageDTO
    ) -> models.TaskFile:
        query = """
        INSERT INTO task_files (
            id, task_id, typeof, path
        )
        VALUES (
            $1, $2, $3, $4
        )
        RETURNING id, task_id, typeof, path, created_at, updated_at
        """
        try:
            result = await tx.fetch_row_one(
                query,
                obj.id,
                obj.task_id,
                obj.typeof,
                obj.path,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task file create error: {e}") from e
        return models.TaskFile(
            id=result.get("id"),
            task_id=result.get("task_id"),
            typeof=result.get("typeof"),
            path=result.get("path"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )
