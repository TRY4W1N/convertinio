import uuid
from collections import defaultdict
from typing import Any

from common.application import schemas
from common.domain import enums as common_enums
from pglib.txmanager import TransactionError, TransactionNoReturnError
from pglib.txmanager.proto import TransactionProto
from uuid_extensions import uuid7

from manager.application import dto, errors
from manager.domain import enums, models, types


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
                common_enums.TaskStatus.CREATED.value,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task create error: {e}") from e

        return models.Task(
            id=types.TaskID(result.get("id")),
            user_id=types.UserID(result.get("user_id")),
            type=common_enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=common_enums.TaskStatus[result.get("status")],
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
            type=common_enums.TaskType[result.get("type")],
            params=result.get("params"),
            status=common_enums.TaskStatus[result.get("status")],
            error=result.get("error"),
            msg=result.get("msg"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def list_tasks_by_user(
        self,
        tx: TransactionProto,
        user_id: types.UserID,
        limit: int,
    ) -> list[dto.TaskListItemDTO]:
        query = """
        SELECT
            id, type, status, error, msg, created_at, updated_at
        FROM tasks
        WHERE user_id = $1
        ORDER BY created_at DESC
        LIMIT $2
        """
        try:
            records = await tx.fetch_rows(query, [user_id, limit])
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Select tasks by user error: {e}") from e

        return [
            dto.TaskListItemDTO(
                id=types.TaskID(record.get("id")),
                type=common_enums.TaskType[record.get("type")],
                status=common_enums.TaskStatus[record.get("status")],
                error=record.get("error"),
                msg=record.get("msg"),
                created_at=record.get("created_at"),
                updated_at=record.get("updated_at"),
            )
            for record in records
        ]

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
            status=common_enums.TaskStatus[result.get("status")],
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
            id, task_id, typeof, path, filename
        )
        VALUES (
            $1, $2, $3, $4, $5
        )
        RETURNING id, task_id, typeof, path, filename, created_at, updated_at
        """
        try:
            result = await tx.fetch_row_one(
                query,
                obj.id,
                obj.task_id,
                obj.typeof.value,
                obj.path,
                obj.filename,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task file create error: {e}") from e
        return models.TaskFile(
            id=result.get("id"),
            task_id=types.TaskID(result.get("task_id")),
            typeof=common_enums.FileType(result.get("typeof")),
            path=result.get("path"),
            filename=result.get("filename"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def list_task_files_by_task(
        self, tx: TransactionProto, task_id: types.TaskID
    ) -> list[models.TaskFile]:
        query = """
        SELECT
            id, task_id, typeof, path, filename, created_at, updated_at
        FROM task_files
        WHERE task_id = $1
        ORDER BY created_at ASC
        """
        try:
            records = await tx.fetch_rows(query, [task_id])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select task files by task error: {e}"
            ) from e

        return [
            models.TaskFile(
                id=record.get("id"),
                task_id=types.TaskID(record.get("task_id")),
                typeof=common_enums.FileType(record.get("typeof")),
                path=record.get("path"),
                filename=record.get("filename"),
                created_at=record.get("created_at"),
                updated_at=record.get("updated_at"),
            )
            for record in records
        ]

    async def create_task_result(
        self, tx: TransactionProto, obj: dto.TaskResultCreateDTO
    ) -> models.TaskResult:
        query = """
        INSERT INTO task_results (
            id, task_id, path, filename
        )
        VALUES (
            $1, $2, $3, $4
        )
        RETURNING id, task_id, path, filename, created_at, updated_at
        """
        result_id = uuid7()
        try:
            result = await tx.fetch_row_one(
                query,
                result_id,
                obj.task_id,
                obj.path,
                obj.filename,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(f"Task result create error: {e}") from e

        return models.TaskResult(
            id=result.get("id"),
            task_id=types.TaskID(result.get("task_id")),
            path=result.get("path"),
            filename=result.get("filename"),
            created_at=result.get("created_at"),
            updated_at=result.get("updated_at"),
        )

    async def list_task_results_by_task(
        self, tx: TransactionProto, task_id: types.TaskID
    ) -> list[models.TaskResult]:
        query = """
        SELECT
            id, task_id, path, filename, created_at, updated_at
        FROM task_results
        WHERE task_id = $1
        ORDER BY created_at ASC
        """
        try:
            records = await tx.fetch_rows(query, [task_id])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select task results by task error: {e}"
            ) from e

        return [
            models.TaskResult(
                id=record.get("id"),
                task_id=types.TaskID(record.get("task_id")),
                path=record.get("path"),
                filename=record.get("filename"),
                created_at=record.get("created_at"),
                updated_at=record.get("updated_at"),
            )
            for record in records
        ]

    async def get_task_result_by_id(
        self,
        tx: TransactionProto,
        task_id: types.TaskID,
        result_id: uuid.UUID,
    ) -> models.TaskResult:
        query = """
        SELECT
            id, task_id, path, filename, created_at, updated_at
        FROM task_results
        WHERE task_id = $1 AND id = $2
        """
        try:
            record = await tx.fetch_row_one(query, task_id, result_id)
        except TransactionNoReturnError as e:
            raise errors.NotFoundError.from_id(result_id) from e

        return models.TaskResult(
            id=record.get("id"),
            task_id=types.TaskID(record.get("task_id")),
            path=record.get("path"),
            filename=record.get("filename"),
            created_at=record.get("created_at"),
            updated_at=record.get("updated_at"),
        )

    async def create_task_result_delivery(
        self, tx: TransactionProto, obj: dto.TaskResultDeliveryCreateDTO
    ) -> models.TaskResultDelivery:
        query = """
        INSERT INTO task_result_deliveries (
            id, task_result_id, channel, status
        )
        VALUES (
            $1, $2, $3, $4
        )
        RETURNING id, task_result_id, channel, status, created_at, updated_at
        """
        delivery_id = uuid7()
        try:
            record = await tx.fetch_row_one(
                query,
                delivery_id,
                obj.task_result_id,
                obj.channel.value,
                obj.status.value,
            )
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Task result delivery create error: {e}"
            ) from e

        return models.TaskResultDelivery(
            id=record.get("id"),
            task_result_id=record.get("task_result_id"),
            channel=enums.TaskResultDeliveryChannel(record.get("channel")),
            status=enums.TaskResultDeliveryStatus(record.get("status")),
            created_at=record.get("created_at"),
            updated_at=record.get("updated_at"),
        )

    async def list_task_result_deliveries(
        self,
        tx: TransactionProto,
        channel: enums.TaskResultDeliveryChannel,
        status: enums.TaskResultDeliveryStatus,
    ) -> list[dto.TaskResultDeliveryDTO]:
        query = """
        SELECT
            task_result_deliveries.id,
            task_result_deliveries.task_result_id,
            task_result_deliveries.channel,
            task_results.task_id,
            task_results.path,
            task_results.filename,
            tasks.user_id
        FROM task_result_deliveries
        JOIN task_results ON task_results.id = task_result_deliveries.task_result_id
        JOIN tasks ON tasks.id = task_results.task_id
        WHERE task_result_deliveries.channel = $1
          AND task_result_deliveries.status = $2
        FOR UPDATE OF task_result_deliveries SKIP LOCKED
        """
        try:
            records = await tx.fetch_rows(query, [channel.value, status.value])
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Select task result deliveries error: {e}"
            ) from e

        return [
            dto.TaskResultDeliveryDTO(
                delivery_id=record.get("id"),
                task_result_id=record.get("task_result_id"),
                task_id=types.TaskID(record.get("task_id")),
                user_id=types.UserID(record.get("user_id")),
                channel=enums.TaskResultDeliveryChannel(record.get("channel")),
                path=record.get("path"),
                filename=record.get("filename"),
            )
            for record in records
        ]

    async def set_task_result_deliveries_status(
        self, tx: TransactionProto, obj: dto.TaskResultDeliveryUpdateStatusDTO
    ) -> None:
        if len(obj.ids) == 0:
            return

        query = """
        UPDATE task_result_deliveries
        SET status = $2, updated_at = NOW()
        WHERE id = ANY($1)
        """
        try:
            await tx.execute(query, obj.ids, obj.status.value)
        except TransactionError as e:
            raise errors.TaskRepositoryError(
                f"Task result deliveries update status error: {e}"
            ) from e

    async def list_task_ids_by_status(
        self, tx: TransactionProto, status: common_enums.TaskStatus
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

    async def list_tasks_for_processing(
        self, tx: TransactionProto, status: common_enums.TaskStatus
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
                    typeof=common_enums.FileType(record.get("typeof")),
                    path=record.get("path"),
                    created_at=record.get("created_at"),
                )
            )

        result: list[schemas.TaskProcessingSchema] = [
            schemas.TaskProcessingSchema(
                id=types.TaskID(record.get("id")),
                type=common_enums.TaskType[record.get("type")],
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
