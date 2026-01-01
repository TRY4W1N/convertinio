from collections import defaultdict
from typing import Any

from common.application import schemas
from common.domain import enums
from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import models, types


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

    async def get(self, tx: TransactionProto, id: types.TaskID) -> models.Task:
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

    async def update_status(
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

    async def update_status_many(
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

    async def create_file(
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

    async def create_result_file(
        self, tx: TransactionProto, obj: dto.TaskFileCreateResultDTO
    ) -> models.TaskFile:
        task_file_obj = dto.TaskFileCreateStorageDTO(
            id=uuid7(),
            task_id=obj.task_id,
            typeof=enums.FileType.RESULT,
            path=obj.path,
        )
        return await self.create_file(tx=tx, obj=task_file_obj)

    async def select_result_transfer(
        self, tx: TransactionProto
    ) -> list[dto.TaskResultTransferDTO]:
        query = """
        SELECT
            task_files.task_id,
            task_files.path,
            tasks.user_id
        FROM task_files
        JOIN tasks ON tasks.id = task_files.task_id
        WHERE task_files.typeof = $1 AND tasks.status = $2
        FOR UPDATE SKIP LOCKED
        """
        try:
            records = await tx.fetch_rows(
                query,
                [enums.FileType.RESULT.value, enums.TaskStatus.SUCCESS.value],
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Select result transfer error: {e}") from e

        return [
            dto.TaskResultTransferDTO(
                task_id=types.TaskID(record.get("task_id")),
                user_id=types.UserID(record.get("user_id")),
                path=record.get("path"),
            )
            for record in records
        ]

    async def delete_result_files(
        self, tx: TransactionProto, task_ids: list[types.TaskID]
    ) -> None:
        if len(task_ids) == 0:
            return

        query = """
        DELETE FROM task_files
        WHERE typeof = $1 AND task_id = ANY($2)
        """
        try:
            await tx.execute(query, enums.FileType.RESULT.value, task_ids)
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Task result files delete error: {e}"
            ) from e

    async def select_transfer(
        self, tx: TransactionProto, status: enums.TaskStatus
    ) -> list[schemas.TaskTransferSchema]:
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
            id, task_id, typeof, path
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

        files_map: dict[types.TaskID, list[schemas.FileTransferSchema]] = defaultdict(
            list
        )
        for record in files_records:
            files_map[types.TaskID(record.get("task_id"))].append(
                schemas.FileTransferSchema(
                    id=record.get("id"),
                    typeof=enums.FileType(record.get("typeof")),
                    path=record.get("path"),
                )
            )

        result: list[schemas.TaskTransferSchema] = [
            schemas.TaskTransferSchema(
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
