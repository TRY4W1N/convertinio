import uuid
from dataclasses import asdict
from datetime import datetime

from common.application import schemas
from common.application import types as common_types
from common.domain import enums
from pglib.txmanager.proto import TransactionManagerProto
from uuid_extensions import uuid7

from manager.application import dto, ports
from manager.domain import types
from manager.domain.enums import TaskResultStatus


async def test_create_task(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)

    # Act
    async with tm.begin() as tx:
        result = await task_repository.create_task(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Assert
    assert result.id is not None
    assert result.user_id == user_id
    assert result.type == task_type
    assert result.params == task_params
    assert result.error is None
    assert result.msg is None
    assert isinstance(result.created_at, datetime)
    assert isinstance(result.updated_at, datetime)
    assert len(asdict(result)) == 9


async def test_get_task(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await task_repository.get_task(tx=tx.to_type(), id=task_model.id)

    # Assert
    assert task_model == result


async def test_create_file(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    task_file_id: uuid.UUID = uuid7()
    task_file_typeof = enums.FileType.VIDEO
    task_file_path = "any_path"
    task_file_obj = dto.TaskFileCreateStorageDTO(
        id=task_file_id,
        task_id=task_model.id,
        typeof=task_file_typeof,
        path=task_file_path,
    )

    # Act
    async with tm.begin() as tx:
        file_model = await task_repository.create_task_file(
            tx=tx.to_type(), obj=task_file_obj
        )
        await tx.commit()

    # Assert
    assert file_model.id == task_file_id
    assert file_model.task_id == task_model.id
    assert file_model.typeof == task_file_typeof
    assert file_model.path == task_file_path
    assert isinstance(file_model.created_at, datetime)
    assert isinstance(file_model.updated_at, datetime)
    assert len(asdict(file_model)) == 6


async def test_create_result(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    task_file_path = "result_path"

    # Act
    async with tm.begin() as tx:
        result_model = await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path=task_file_path,
            ),
        )
        await tx.commit()

    # Assert
    assert result_model.task_id == task_model.id
    assert result_model.path == task_file_path
    assert result_model.status == TaskResultStatus.CREATED
    assert isinstance(result_model.created_at, datetime)
    assert isinstance(result_model.updated_at, datetime)
    assert len(asdict(result_model)) == 5


async def test_select_task_results_and_update_status(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_params = common_types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=task_params,
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(
                id=task_model.id, status=enums.TaskStatus.SUCCESS
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path="result_path",
            ),
        )
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        task_ids = await task_repository.list_task_ids_by_status(
            tx=tx.to_type(), status=enums.TaskStatus.SUCCESS
        )
        transfer_list = await task_repository.list_task_results(
            tx=tx.to_type(), task_ids=task_ids
        )

    # Assert
    assert len(task_ids) == 1
    assert len(transfer_list) == 1
    transfer_item = transfer_list[0]
    assert transfer_item.task_id == task_model.id
    assert transfer_item.user_id == user_id
    assert transfer_item.path == "result_path"

    # Act
    async with tm.begin() as tx:
        await task_repository.set_task_results_status(
            tx=tx.to_type(),
            obj=dto.TaskResultUpdateStatusDTO(
                items=[
                    dto.TaskResultKeyDTO(
                        task_id=task_model.id,
                        path="result_path",
                    )
                ],
                status=TaskResultStatus.SENT,
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        transfer_list = await task_repository.list_task_results(
            tx=tx.to_type(), task_ids=[task_model.id]
        )

    # Assert
    assert transfer_list == []


async def test_update_status(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    assert task_model.status == enums.TaskStatus.CREATED  # default status = 'CREATED'
    new_status = enums.TaskStatus.READY_TO_QUEUE

    # Act
    async with tm.begin() as tx:
        task_status = await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(id=task_model.id, status=new_status),
        )
        await tx.commit()

    # Assert
    assert task_status.id == task_model.id
    assert task_status.status == new_status
    assert task_status.user_id == task_model.user_id


async def test_update_status_many(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        task_model_2 = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    assert task_model.status == enums.TaskStatus.CREATED  # default status = 'CREATED'
    assert task_model_2.status == enums.TaskStatus.CREATED  # default status = 'CREATED'
    new_status = enums.TaskStatus.READY_TO_QUEUE
    new_error = "F"
    new_msg = "call aboba"

    # Act
    task_update_obj = dto.TaskUpdateStatusManyDTO(
        ids=[task_model.id, task_model_2.id],
        status=new_status,
        error=new_error,
        msg=new_msg,
    )
    async with tm.begin() as tx:
        await task_repository.set_task_status_bulk(tx=tx.to_type(), obj=task_update_obj)
        await tx.commit()

    # Assert
    async with tm.begin() as tx:
        task_model_update = await task_repository.get_task(
            tx=tx.to_type(), id=task_model.id
        )
        task_model_2_update = await task_repository.get_task(
            tx=tx.to_type(), id=task_model_2.id
        )

    assert task_model_update.status == new_status
    assert task_model_2_update.status == new_status
    assert task_model_update.error == new_error
    assert task_model_2_update.error == new_error
    assert task_model_update.msg == new_msg
    assert task_model_2_update.msg == new_msg
    assert task_model_update.msg == new_msg
    assert task_model_2_update.msg == new_msg
    assert task_model_update.updated_at > task_model.updated_at
    assert task_model_2_update.updated_at > task_model_2.updated_at


async def test_select_transfer(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    # Arrange
    transfer_status = enums.TaskStatus.READY_TO_QUEUE

    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        task_model_2 = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        _ = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()

    async with tm.begin() as tx:
        await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(id=task_model.id, status=transfer_status),
        )
        await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(id=task_model_2.id, status=transfer_status),
        )
        # task_3 skipped, has default `CREATED`
        await tx.commit()

    async with tm.begin() as tx:
        # task_1 files
        file_model = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model.id,
                typeof=enums.FileType.VIDEO,
                path="path_3",
            ),
        )
        file_model_2 = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model.id,
                typeof=enums.FileType.SUBTITLE,
                path="path_3",
            ),
        )
        # task_2 files
        file_model_3 = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model_2.id,
                typeof=enums.FileType.VIDEO,
                path="path_3",
            ),
        )
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        transfer_list = await task_repository.list_tasks_for_processing(
            tx=tx.to_type(), status=transfer_status
        )

    # Assert
    assert len(transfer_list) == 2
    assert {item.id for item in transfer_list} == {task_model.id, task_model_2.id}
    for item in transfer_list:
        assert isinstance(item, schemas.TaskProcessingSchema)
        if item.id == task_model.id:
            assert {file.id for file in item.files} == {file_model.id, file_model_2.id}

        if item.id == task_model_2:
            assert {file.id for file in item.files} == {
                file_model_3.id,
            }
