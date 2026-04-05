import uuid
from dataclasses import asdict
from datetime import UTC, datetime, timedelta

from common.application import schemas
from common.application import types as common_types
from common.domain import enums as common_enums
from pglib.txmanager.proto import TransactionManagerProto
from uuid_extensions import uuid7

from manager.application import dto
from manager.application.ports import TaskRepositoryProto
from manager.domain import enums, types


async def test_create_task(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_type = common_enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)

    async with tm.begin() as tx:
        result = await task_repository.create_task(tx=tx.to_type(), obj=obj)
        await tx.commit()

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
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_type = common_enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=obj)
        await tx.commit()

    async with tm.begin() as tx:
        result = await task_repository.get_task(tx=tx.to_type(), id=task_model.id)

    assert task_model == result


async def test_list_tasks_by_user_orders_desc_and_applies_limit(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    other_user_id = types.UserID(uuid7())
    async with tm.begin() as tx:
        await tx.to_type().execute("INSERT INTO users(id) VALUES ($1)", other_user_id)
        await tx.commit()

    created_tasks: list[types.TaskID] = []
    base_time = datetime.now(UTC)
    for index in range(3):
        async with tm.begin() as tx:
            task = await task_repository.create_task(
                tx=tx.to_type(),
                obj=dto.TaskCreateDTO(
                    user_id=user_id,
                    type=common_enums.TaskType.SUBTITLING,
                    params=common_types.ParamMap({"order": index}),
                ),
            )
            await tx.to_type().execute(
                """
                UPDATE tasks
                SET created_at = $2, updated_at = $2
                WHERE id = $1
                """,
                task.id,
                base_time + timedelta(minutes=index),
            )
            await tx.commit()
            created_tasks.append(task.id)

    async with tm.begin() as tx:
        await task_repository.create_task(
            tx=tx.to_type(),
            obj=dto.TaskCreateDTO(
                user_id=other_user_id,
                type=common_enums.TaskType.COMPRESSION,
                params=common_types.ParamMap({"foreign": True}),
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        result = await task_repository.list_tasks_by_user(
            tx=tx.to_type(),
            user_id=user_id,
            limit=2,
        )

    assert [item.id for item in result] == [created_tasks[2], created_tasks[1]]
    assert len(result) == 2


async def test_create_file(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_type = common_enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()

    task_file_id: uuid.UUID = uuid7()
    task_file_typeof = common_enums.FileType.VIDEO
    task_file_path = "any_path"
    task_file_obj = dto.TaskFileCreateStorageDTO(
        id=task_file_id,
        task_id=task_model.id,
        typeof=task_file_typeof,
        path=task_file_path,
        filename="source.mp4",
    )

    async with tm.begin() as tx:
        file_model = await task_repository.create_task_file(
            tx=tx.to_type(), obj=task_file_obj
        )
        await tx.commit()

    assert file_model.id == task_file_id
    assert file_model.task_id == task_model.id
    assert file_model.typeof == task_file_typeof
    assert file_model.path == task_file_path
    assert file_model.filename == "source.mp4"
    assert isinstance(file_model.created_at, datetime)
    assert isinstance(file_model.updated_at, datetime)
    assert len(asdict(file_model)) == 7


async def test_create_result(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_type = common_enums.TaskType.SUBTITLING
    task_params = common_types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()

    async with tm.begin() as tx:
        result_model = await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path="result_path",
                filename="video_result.mp4",
            ),
        )
        await tx.commit()

    assert result_model.id is not None
    assert result_model.task_id == task_model.id
    assert result_model.path == "result_path"
    assert result_model.filename == "video_result.mp4"
    assert isinstance(result_model.created_at, datetime)
    assert isinstance(result_model.updated_at, datetime)
    assert len(asdict(result_model)) == 6


async def test_list_task_results_by_task_and_get_result_by_id(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=common_enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(
                id=task_model.id,
                status=common_enums.TaskStatus.SUCCESS,
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        result_1 = await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path="result_path_1",
                filename="result_1.mp4",
            ),
        )
        result_2 = await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path="result_path_2",
                filename="result_2.mp4",
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        result_list = await task_repository.list_task_results_by_task(
            tx=tx.to_type(),
            task_id=task_model.id,
        )
        result_item = await task_repository.get_task_result_by_id(
            tx=tx.to_type(),
            task_id=task_model.id,
            result_id=result_2.id,
        )

    assert [item.path for item in result_list] == ["result_path_1", "result_path_2"]
    assert [item.filename for item in result_list] == ["result_1.mp4", "result_2.mp4"]
    assert {item.id for item in result_list} == {result_1.id, result_2.id}
    assert result_item == result_2


async def test_create_and_update_task_result_delivery(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=common_enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(
                id=task_model.id,
                status=common_enums.TaskStatus.SUCCESS,
            ),
        )
        task_result = await task_repository.create_task_result(
            tx=tx.to_type(),
            obj=dto.TaskResultCreateDTO(
                task_id=task_model.id,
                path="result_path",
                filename="video_result.mp4",
            ),
        )
        delivery = await task_repository.create_task_result_delivery(
            tx=tx.to_type(),
            obj=dto.TaskResultDeliveryCreateDTO(
                task_result_id=task_result.id,
                channel=enums.TaskResultDeliveryChannel.TELEGRAM,
            ),
        )
        await tx.commit()

    assert delivery.id is not None
    assert delivery.task_result_id == task_result.id
    assert delivery.channel == enums.TaskResultDeliveryChannel.TELEGRAM
    assert delivery.status == enums.TaskResultDeliveryStatus.PENDING

    async with tm.begin() as tx:
        transfer_list = await task_repository.list_task_result_deliveries(
            tx=tx.to_type(),
            channel=enums.TaskResultDeliveryChannel.TELEGRAM,
            status=enums.TaskResultDeliveryStatus.PENDING,
        )

    assert len(transfer_list) == 1
    transfer_item = transfer_list[0]
    assert transfer_item.delivery_id == delivery.id
    assert transfer_item.task_result_id == task_result.id
    assert transfer_item.task_id == task_model.id
    assert transfer_item.user_id == user_id
    assert transfer_item.channel == enums.TaskResultDeliveryChannel.TELEGRAM
    assert transfer_item.path == "result_path"
    assert transfer_item.filename == "video_result.mp4"

    async with tm.begin() as tx:
        await task_repository.set_task_result_deliveries_status(
            tx=tx.to_type(),
            obj=dto.TaskResultDeliveryUpdateStatusDTO(
                ids=[delivery.id],
                status=enums.TaskResultDeliveryStatus.SENT,
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        transfer_list = await task_repository.list_task_result_deliveries(
            tx=tx.to_type(),
            channel=enums.TaskResultDeliveryChannel.TELEGRAM,
            status=enums.TaskResultDeliveryStatus.PENDING,
        )

    assert transfer_list == []


async def test_update_status(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=common_enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    assert task_model.status == common_enums.TaskStatus.CREATED
    new_status = common_enums.TaskStatus.READY_TO_QUEUE

    async with tm.begin() as tx:
        task_status = await task_repository.set_task_status(
            tx=tx.to_type(),
            obj=dto.TaskUpdateStatusDTO(id=task_model.id, status=new_status),
        )
        await tx.commit()

    assert task_status.id == task_model.id
    assert task_status.status == new_status
    assert task_status.user_id == task_model.user_id


async def test_update_status_many(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=common_enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"super": "param"}),
    )
    async with tm.begin() as tx:
        task_model = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        task_model_2 = await task_repository.create_task(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    assert task_model.status == common_enums.TaskStatus.CREATED
    assert task_model_2.status == common_enums.TaskStatus.CREATED
    new_status = common_enums.TaskStatus.READY_TO_QUEUE
    new_error = "F"
    new_msg = "call aboba"

    task_update_obj = dto.TaskUpdateStatusManyDTO(
        ids=[task_model.id, task_model_2.id],
        status=new_status,
        error=new_error,
        msg=new_msg,
    )
    async with tm.begin() as tx:
        await task_repository.set_task_status_bulk(tx=tx.to_type(), obj=task_update_obj)
        await tx.commit()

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
    assert task_model_update.updated_at > task_model.updated_at
    assert task_model_2_update.updated_at > task_model_2.updated_at


async def test_select_transfer(
    tm: TransactionManagerProto,
    task_repository: TaskRepositoryProto,
    user_id: types.UserID,
) -> None:
    transfer_status = common_enums.TaskStatus.READY_TO_QUEUE

    task_obj = dto.TaskCreateDTO(
        user_id=user_id,
        type=common_enums.TaskType.SUBTITLING,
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
        await tx.commit()

    async with tm.begin() as tx:
        file_model = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model.id,
                typeof=common_enums.FileType.VIDEO,
                path="path_3",
                filename="video_1.mp4",
            ),
        )
        file_model_2 = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model.id,
                typeof=common_enums.FileType.SUBTITLE,
                path="path_3",
                filename="subtitle_1.srt",
            ),
        )
        file_model_3 = await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid7(),
                task_id=task_model_2.id,
                typeof=common_enums.FileType.VIDEO,
                path="path_3",
                filename="video_2.mp4",
            ),
        )
        await tx.commit()

    async with tm.begin() as tx:
        transfer_list = await task_repository.list_tasks_for_processing(
            tx=tx.to_type(), status=transfer_status
        )

    assert len(transfer_list) == 2
    assert {item.id for item in transfer_list} == {task_model.id, task_model_2.id}
    for item in transfer_list:
        assert isinstance(item, schemas.TaskProcessingSchema)
        if item.id == task_model.id:
            assert {file.id for file in item.files} == {file_model.id, file_model_2.id}

        if item.id == task_model_2.id:
            assert {file.id for file in item.files} == {file_model_3.id}
