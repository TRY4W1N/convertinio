from collections import defaultdict
from typing import Any

from common.application import schemas
from common.domain import enums
from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import models, types
from manager.domain.enums import TaskResultStatus


class TaskRepositoryPostgres:
    async def create_task(
        self, tx: TransactionProto, obj: dto.TaskCreateDTO
    ) -> models.Task:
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
            id=types.TaskID(result.get("id")),
            user_id=types.UserID(result.get("user_id")),
            type=enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=enums.TaskStatus[result.get("status")],
            error=result.get("error"),
            msg=result.get("msg"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def get_task(self, tx: TransactionProto, id: types.TaskID) -> models.Task:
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
            id=types.TaskID(result.get("id")),
            user_id=types.UserID(result.get("user_id")),
            type=enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=enums.TaskStatus[result.get("status")],
            error=result.get("error"),
            msg=result.get("msg"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def set_task_status(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusDTO
    ) -> dto.TaskStatusDTO:
        set_clause, where_clause, arguments = update_status_to_stmt(obj=obj)

        query = f"""
        UPDATE tasks
        SET {set_clause}
        WHERE {where_clause}
        RETURNING id, user_id, status
        """
        try:
            result = await tx.fetch_row_one(query, *arguments)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(obj.id) from e
        return dto.TaskStatusDTO(
            id=types.TaskID(result.get("id")),
            user_id=types.UserID(result.get("user_id")),
            status=enums.TaskStatus[result.get("status")],
        )

    async def set_task_status_bulk(
        self, tx: TransactionProto, obj: dto.TaskUpdateStatusManyDTO
    ) -> None:
        if len(obj.ids) == 0:
            return

        set_clause, where_clause, arguments = update_status_many_to_stmt(obj=obj)

        query = f"""
        UPDATE tasks
        SET {set_clause}
        WHERE {where_clause}
        """

        try:
            await tx.execute(query, *arguments)
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Task update status many error: {e}"
            ) from e

    async def create_task_file(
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
                obj.typeof.value,
                obj.path,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task file create error: {e}") from e
        return models.TaskFile(
            id=result.get("id"),
            task_id=types.TaskID(result.get("task_id")),
            typeof=enums.FileType(result.get("typeof")),
            path=result.get("path"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def create_task_result(
        self, tx: TransactionProto, obj: dto.TaskResultCreateDTO
    ) -> models.TaskResult:
        query = """
        INSERT INTO task_results (
            task_id, path, status
        )
        VALUES (
            $1, $2, $3
        )
        RETURNING task_id, path, status, created_at, updated_at
        """
        try:
            result = await tx.fetch_row_one(
                query,
                obj.task_id,
                obj.path,
                obj.status.value,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task result create error: {e}") from e

        return models.TaskResult(
            task_id=types.TaskID(result.get("task_id")),
            path=result.get("path"),
            status=TaskResultStatus(result.get("status")),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def list_task_ids_by_status(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[types.TaskID]:
        query = """
        SELECT id
        FROM tasks
        WHERE status = $1
        FOR UPDATE SKIP LOCKED
        """
        try:
            records = await tx.fetch_rows(query, [status.value])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select task ids by status error: {e}"
            ) from e

        return [types.TaskID(record.get("id")) for record in records]

    async def list_task_results(
        self, tx: TransactionProto, task_ids: list[types.TaskID]
    ) -> list[dto.TaskResultTelegramSendDTO]:
        if len(task_ids) == 0:
            return []

        query = """
        SELECT
            task_results.task_id,
            task_results.path,
            tasks.user_id,
            tasks.created_at
        FROM task_results
        JOIN tasks ON tasks.id = task_results.task_id
        WHERE task_results.task_id = ANY($1)
          AND task_results.status = $2
        FOR UPDATE SKIP LOCKED
        """
        try:
            records = await tx.fetch_rows(
                query,
                [task_ids, TaskResultStatus.CREATED.value],
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select task results for transfer error: {e}"
            ) from e

        return [
            dto.TaskResultTelegramSendDTO(
                task_id=types.TaskID(record.get("task_id")),
                user_id=types.UserID(record.get("user_id")),
                path=record.get("path"),
            )
            for record in records
        ]

    async def set_task_results_status(
        self, tx: TransactionProto, obj: dto.TaskResultUpdateStatusDTO
    ) -> None:
        if len(obj.items) == 0:
            return

        task_ids = [item.task_id for item in obj.items]
        paths = [item.path for item in obj.items]
        query = """
        UPDATE task_results
        SET status = $3, updated_at = NOW()
        WHERE (task_id, path) IN (
            SELECT * FROM UNNEST($1::uuid[], $2::text[])
        )
        """
        try:
            await tx.execute(query, task_ids, paths, obj.status.value)
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Task results update status error: {e}"
            ) from e

    async def list_tasks_for_processing(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[schemas.TaskProcessingSchema]:
        query_task = """
        SELECT
            id, type, params
        FROM tasks
        WHERE status = $1
        FOR UPDATE
        """

        try:
            task_records = await tx.fetch_rows(query_task, [status.value])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select tasks for transfer error: {e}"
            ) from e

        task_ids = [types.TaskID(record.get("id")) for record in task_records]
        query_files = """
        SELECT
            id, task_id, typeof, path, created_at
        FROM task_files
        WHERE task_id = ANY($1)
        FOR UPDATE
        """

        try:
            files_records = await tx.fetch_rows(query_files, [task_ids])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select files for transfer error: {e}"
            ) from e

        files_map: dict[types.TaskID, list[schemas.FileProcessingSchema]] = defaultdict(
            list
        )
        for record in files_records:
            files_map[types.TaskID(record.get("task_id"))].append(
                schemas.FileProcessingSchema(
                    id=record.get("id"),
                    typeof=enums.FileType(record.get("typeof")),
                    path=record.get("path"),
                    created_at=record.get("created_at"),
                )
            )

        result: list[schemas.TaskProcessingSchema] = [
            schemas.TaskProcessingSchema(
                id=types.TaskID(record.get("id")),
                type=enums.TaskType[record.get("type")],
                params=record.get("params"),
                files=files_map[types.TaskID(record.get("id"))],
            )
            for record in task_records
        ]

        return result


def update_status_to_stmt(
    obj: dto.TaskUpdateStatusDTO,
) -> tuple[str, str, list[Any]]:  # noqa: E501
    arguments: list[Any] = []
    position = 1

    # Make where clause
    where_clauses: list[str] = [f"id = ${position}"]
    arguments.append(obj.id)
    position += 1

    # Make where clause
    set_clauses: list[str] = [f"status = ${position}"]
    arguments.append(obj.status.value)
    position += 1

    if obj.error is not None:
        set_clauses.append(f"error = ${position}")
        arguments.append(obj.error)
        position += 1

    if obj.msg is not None:
        set_clauses.append(f"msg = ${position}")
        arguments.append(obj.msg)
        position += 1

    set_clauses.append("updated_at = NOW()")

    return ", ".join(set_clauses), " AND ".join(where_clauses), arguments


def update_status_many_to_stmt(
    obj: dto.TaskUpdateStatusManyDTO,
) -> tuple[str, str, list[Any]]:  # noqa: E501
    arguments: list[Any] = []
    position = 1

    # Make where clause
    where_clauses: list[str] = [f"id = any(${position})"]
    arguments.append(obj.ids)
    position += 1

    # Make where clause
    set_clauses: list[str] = [f"status = ${position}"]
    arguments.append(obj.status.value)
    position += 1

    if obj.error is not None:
        set_clauses.append(f"error = ${position}")
        arguments.append(obj.error)
        position += 1

    if obj.msg is not None:
        set_clauses.append(f"msg = ${position}")
        arguments.append(obj.msg)
        position += 1

    set_clauses.append("updated_at = NOW()")

    return ", ".join(set_clauses), " AND ".join(where_clauses), arguments
