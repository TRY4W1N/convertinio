import uuid
from dataclasses import asdict
from datetime import datetime

from pglib.txmanager.proto import TransactionManagerProto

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
