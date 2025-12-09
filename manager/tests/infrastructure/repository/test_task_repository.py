import uuid
from dataclasses import asdict
from datetime import datetime

from pglib.txmanager.proto import TransactionManagerProto
from uuid_extensions import uuid7

from manager.application import dto, ports, types
from manager.domain import enums


async def test_create_task(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: uuid.UUID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)

    # Act
    async with tm.begin() as tx:
        result = await task_repository.create(tx=tx.to_type(), obj=obj)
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
    user_id: uuid.UUID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = types.ParamMap({"super": "param"})
    obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create(tx=tx.to_type(), obj=obj)
        await tx.commit()

    # Act
    async with tm.begin() as tx:
        result = await task_repository.get(tx=tx.to_type(), id=task_model.id)

    # Assert
    assert task_model == result


async def test_add_file(
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_id: uuid.UUID,
) -> None:
    # Arrange
    task_type = enums.TaskType.SUBTITLING
    task_params = types.ParamMap({"super": "param"})
    task_obj = dto.TaskCreateDTO(user_id=user_id, type=task_type, params=task_params)
    async with tm.begin() as tx:
        task_model = await task_repository.create(tx=tx.to_type(), obj=task_obj)
        await tx.commit()
    task_file_id: uuid.UUID = uuid7()
    task_file_typeof = "sabus_type"
    task_file_path = "any_path"
    task_file_obj = dto.TaskFileCreateStorageDTO(
        id=task_file_id,
        task_id=task_model.id,
        typeof=task_file_typeof,
        path=task_file_path,
    )

    # Act
    async with tm.begin() as tx:
        file_model = await task_repository.add_file(tx=tx.to_type(), obj=task_file_obj)

    # Assert
    assert file_model.id == task_file_id
    assert file_model.task_id == task_model.id
    assert file_model.typeof == task_file_typeof
    assert file_model.path == task_file_path
    assert isinstance(file_model.created_at, datetime)
    assert isinstance(file_model.updated_at, datetime)
    assert len(asdict(file_model)) == 6
