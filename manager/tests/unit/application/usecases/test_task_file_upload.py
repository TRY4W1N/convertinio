import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums
from s3lib.exception import S3Error

from manager.application import dto, errors
from manager.application.usecases import TaskFileUploadUsecase
from manager.domain import models, types


async def test_task_file_upload_not_owner_raises_not_found() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        filename="clip.mp4",
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    file_storage.upload.assert_not_called()
    task_repository.create_task_file.assert_not_called()


async def test_task_file_upload_success() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        filename="clip.mp4",
    )
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    task_file = models.TaskFile(
        id=uuid.uuid4(),
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path="work",
        filename="clip.mp4",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock(return_value=task_file)

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act
    result = await usecase.execute(
        obj=obj,
        file=Mock(filename="ignored-by-usecase.mp4"),
        user_identity=user_identity,
    )

    # Assert
    assert result == task_file
    authorization_service.is_owner_task.assert_awaited_once_with(
        tx=tx, user_identity=user_identity, task_id=task_id
    )
    file_storage.upload.assert_awaited_once()
    metadata = file_storage.upload.await_args.kwargs["metadata"]
    assert isinstance(metadata, dto.FileUploadMetadataDTO)
    assert metadata.file_type == obj.typeof
    assert metadata.ttl_seconds == 10
    task_repository.create_task_file.assert_awaited_once()
    create_obj = task_repository.create_task_file.await_args.kwargs["obj"]
    assert create_obj.filename == "clip.mp4"
    tx.commit.assert_awaited_once()


async def test_task_file_upload_uses_file_id_when_filename_missing() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(task_id=task_id, typeof=enums.FileType.VIDEO)
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act
    await usecase.execute(obj=obj, file=Mock(filename=None), user_identity=user_identity)

    # Assert
    create_obj = task_repository.create_task_file.await_args.kwargs["obj"]
    assert create_obj.filename == str(create_obj.id)


async def test_task_file_upload_invalid_status_raises() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(task_id=task_id, typeof=enums.FileType.VIDEO)
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.SUCCESS,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidOperationError):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    file_storage.upload.assert_not_called()
    task_repository.create_task_file.assert_not_called()


async def test_task_file_upload_storage_error_raises() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(task_id=task_id, typeof=enums.FileType.VIDEO)
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock(side_effect=S3Error("upload failed"))

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(S3Error):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    task_repository.create_task_file.assert_not_called()


async def test_task_file_upload_rejects_second_cutting_file() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        filename="clip.mp4",
    )
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.VIDEO_CUTTING,
        params=common_types.ParamMap({}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    existing_file = models.TaskFile(
        id=uuid.uuid4(),
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path="work/existing",
        filename="existing.mp4",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.list_task_files_by_task = AsyncMock(return_value=[existing_file])
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidOperationError):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    file_storage.upload.assert_not_called()
    task_repository.create_task_file.assert_not_called()
    tx.commit.assert_not_called()


async def test_task_file_upload_repository_error_deletes_file() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(task_id=task_id, typeof=enums.FileType.VIDEO)
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()
    file_storage.delete = AsyncMock()

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    file_storage.delete.assert_awaited_once()
    tx.commit.assert_not_called()


async def test_task_file_upload_repository_error_delete_fails() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileCreateDTO(task_id=task_id, typeof=enums.FileType.VIDEO)
    task = models.Task(
        id=task_id,
        user_id=user_id,
        type=enums.TaskType.SUBTITLING,
        params=common_types.ParamMap({"k": "v"}),
        status=enums.TaskStatus.CREATED,
        error=None,
        msg=None,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()

    tm = Mock()
    tm.begin = Mock(return_value=tx)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    file_storage = Mock()
    file_storage.upload = AsyncMock()
    file_storage.delete = AsyncMock(side_effect=S3Error("delete failed"))

    usecase = TaskFileUploadUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute(obj=obj, file=Mock(), user_identity=user_identity)
    file_storage.delete.assert_awaited_once()
    tx.commit.assert_not_called()
