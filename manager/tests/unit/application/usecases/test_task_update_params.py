import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import schemas as common_schemas
from common.application import types as common_types
from common.domain import enums

from manager.application import errors
from manager.application.usecases.task_update_params import TaskUpdateParamsUsecase
from manager.domain import models, types


def _make_user_identity(user_id: types.UserID) -> models.UserIdentity:
    return models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def _make_task(
    *,
    task_id: types.TaskID,
    user_id: types.UserID,
    task_type: enums.TaskType,
    params: common_types.ParamMap,
    status: enums.TaskStatus = enums.TaskStatus.CREATED,
) -> models.Task:
    return models.Task(
        id=task_id,
        user_id=user_id,
        type=task_type,
        params=params,
        status=status,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


async def test_task_update_params_updates_generic_task_params() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    updated_task = _make_task(
        task_id=task_id,
        user_id=user_id,
        task_type=enums.TaskType.COMPRESSION,
        params=common_types.ParamMap({"level": "STRONG"}),
    )

    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(
        return_value=_make_task(
            task_id=task_id,
            user_id=user_id,
            task_type=enums.TaskType.COMPRESSION,
            params=common_types.ParamMap({"level": "LIGHT"}),
        )
    )
    task_repository.update_task_params = AsyncMock(return_value=updated_task)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskUpdateParamsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act
    result = await usecase.execute(
        task_id=task_id,
        params={"level": "strong"},
        user_identity=user_identity,
    )

    # Assert
    assert result == updated_task
    update_obj = task_repository.update_task_params.await_args.kwargs["obj"]
    assert update_obj.params == {"level": "STRONG"}
    tx.commit.assert_awaited_once()


async def test_task_update_params_validates_cutting_against_analysis() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    file_id = uuid.uuid4()
    updated_task = _make_task(
        task_id=task_id,
        user_id=user_id,
        task_type=enums.TaskType.VIDEO_CUTTING,
        params=common_types.ParamMap({"start_seconds": 1.0, "end_seconds": 4.5}),
    )

    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(
        return_value=_make_task(
            task_id=task_id,
            user_id=user_id,
            task_type=enums.TaskType.VIDEO_CUTTING,
            params=common_types.ParamMap({}),
        )
    )
    task_repository.list_task_files_by_task = AsyncMock(
        return_value=[
            models.TaskFile(
                id=file_id,
                task_id=task_id,
                typeof=enums.FileType.VIDEO,
                path="work/video.mp4",
                filename="video.mp4",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        ]
    )
    task_repository.get_task_file_analysis = AsyncMock(
        return_value=models.TaskFileAnalysis(
            id=uuid.uuid4(),
            task_id=task_id,
            file_id=file_id,
            file_type=enums.FileType.VIDEO,
            analysis_type=enums.FileAnalysisType.MEDIA_INFO,
            status=enums.FileAnalysisStatus.SUCCESS,
            payload=common_schemas.VideoFileAnalysisResultSchema(duration_seconds=10.0),
            error=None,
            msg=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    task_repository.update_task_params = AsyncMock(return_value=updated_task)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskUpdateParamsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act
    result = await usecase.execute(
        task_id=task_id,
        params={"start_seconds": 1, "end_seconds": 4.54},
        user_identity=user_identity,
    )

    # Assert
    assert result == updated_task
    update_obj = task_repository.update_task_params.await_args.kwargs["obj"]
    assert update_obj.params == {"start_seconds": 1.0, "end_seconds": 4.5}


async def test_task_update_params_rejects_cutting_range_outside_duration() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = _make_user_identity(user_id)
    file_id = uuid.uuid4()

    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(
        return_value=_make_task(
            task_id=task_id,
            user_id=user_id,
            task_type=enums.TaskType.VIDEO_CUTTING,
            params=common_types.ParamMap({}),
        )
    )
    task_repository.list_task_files_by_task = AsyncMock(
        return_value=[
            models.TaskFile(
                id=file_id,
                task_id=task_id,
                typeof=enums.FileType.VIDEO,
                path="work/video.mp4",
                filename="video.mp4",
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )
        ]
    )
    task_repository.get_task_file_analysis = AsyncMock(
        return_value=models.TaskFileAnalysis(
            id=uuid.uuid4(),
            task_id=task_id,
            file_id=file_id,
            file_type=enums.FileType.VIDEO,
            analysis_type=enums.FileAnalysisType.MEDIA_INFO,
            status=enums.FileAnalysisStatus.SUCCESS,
            payload=common_schemas.VideoFileAnalysisResultSchema(duration_seconds=3.0),
            error=None,
            msg=None,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
    )
    task_repository.update_task_params = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    usecase = TaskUpdateParamsUsecase(
        tm=tm,
        task_repository=task_repository,
        authorization_service=authorization_service,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidTaskParamsError):
        await usecase.execute(
            task_id=task_id,
            params={"start_seconds": 1.0, "end_seconds": 5.0},
            user_identity=user_identity,
        )
    task_repository.update_task_params.assert_not_called()
