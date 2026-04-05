import uuid
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock

import pytest
from common.application import types as common_types
from common.domain import enums
from s3lib.exception import S3Error

from manager.application import dto, errors
from manager.application.usecases import TaskFileUploadTelegramUsecase
from manager.domain import models, types


def _build_tx() -> Mock:
    tx = Mock()
    tx.__aenter__ = AsyncMock(return_value=tx)
    tx.__aexit__ = AsyncMock(return_value=None)
    tx.to_type = Mock(return_value=tx)
    tx.commit = AsyncMock()
    return tx


async def test_task_file_upload_telegram_success_uploads_files() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1", typeof=enums.FileType.VIDEO
            ),
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-2", typeof=enums.FileType.VIDEO
            ),
        ],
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
    task_file_1 = models.TaskFile(
        id=uuid.uuid4(),
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path="work",
        filename="first.mp4",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    task_file_2 = models.TaskFile(
        id=uuid.uuid4(),
        task_id=task_id,
        typeof=enums.FileType.VIDEO,
        path="work",
        filename="second.mp4",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    tx_check = _build_tx()
    tx_1 = _build_tx()
    tx_2 = _build_tx()

    tm = Mock()
    tm.begin = Mock(side_effect=[tx_check, tx_1, tx_2])

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock(side_effect=[task_file_1, task_file_2])

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock(side_effect=[b"first", b"second"])

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act
    result = await usecase.execute(obj=obj, user_identity=user_identity)

    # Assert
    assert result == [task_file_1, task_file_2]
    authorization_service.is_owner_task.assert_awaited_once_with(
        tx=tx_check, user_identity=user_identity, task_id=task_id
    )
    task_repository.get_task.assert_awaited_once_with(tx=tx_check, id=task_id)
    assert telegram_file_storage.download.await_count == 2
    assert file_storage.upload.await_count == 2
    metadata_first = file_storage.upload.await_args_list[0].kwargs["metadata"]
    metadata_second = file_storage.upload.await_args_list[1].kwargs["metadata"]
    assert isinstance(metadata_first, dto.FileUploadMetadataDTO)
    assert isinstance(metadata_second, dto.FileUploadMetadataDTO)
    assert metadata_first.file_type == enums.FileType.VIDEO
    assert metadata_second.file_type == enums.FileType.VIDEO
    assert metadata_first.ttl_seconds == 10
    assert metadata_second.ttl_seconds == 10
    assert task_repository.create_task_file.await_count == 2
    first_obj = task_repository.create_task_file.await_args_list[0].kwargs["obj"]
    second_obj = task_repository.create_task_file.await_args_list[1].kwargs["obj"]
    assert first_obj.filename == str(first_obj.id)
    assert second_obj.filename == str(second_obj.id)
    tx_check.commit.assert_not_called()
    tx_1.commit.assert_awaited_once()
    tx_2.commit.assert_awaited_once()


async def test_task_file_upload_telegram_preserves_provided_filename() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1",
                typeof=enums.FileType.VIDEO,
                filename="clip.mp4",
            )
        ],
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
    tx_check = _build_tx()
    tx_upload = _build_tx()

    tm = Mock()
    tm.begin = Mock(side_effect=[tx_check, tx_upload])

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock(return_value=b"first")

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act
    await usecase.execute(obj=obj, user_identity=user_identity)

    # Assert
    create_obj = task_repository.create_task_file.await_args.kwargs["obj"]
    assert create_obj.filename == "clip.mp4"


async def test_task_file_upload_telegram_not_owner_raises_not_found() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1", typeof=enums.FileType.VIDEO
            )
        ],
    )
    tx_check = _build_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx_check)

    task_repository = Mock()
    task_repository.get_task = AsyncMock()
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=False)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock()

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.NotFoundError):
        await usecase.execute(obj=obj, user_identity=user_identity)
    telegram_file_storage.download.assert_not_called()
    file_storage.upload.assert_not_called()
    task_repository.create_task_file.assert_not_called()


async def test_task_file_upload_telegram_invalid_status_raises() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1", typeof=enums.FileType.VIDEO
            )
        ],
    )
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
    tx_check = _build_tx()

    tm = Mock()
    tm.begin = Mock(return_value=tx_check)

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock()

    file_storage = Mock()
    file_storage.upload = AsyncMock()

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.InvalidOperationError):
        await usecase.execute(obj=obj, user_identity=user_identity)
    telegram_file_storage.download.assert_not_called()
    file_storage.upload.assert_not_called()
    task_repository.create_task_file.assert_not_called()


async def test_task_file_upload_telegram_storage_error_raises() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1", typeof=enums.FileType.VIDEO
            )
        ],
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
    tx_check = _build_tx()
    tx_file = _build_tx()

    tm = Mock()
    tm.begin = Mock(side_effect=[tx_check, tx_file])

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock()

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock(return_value=b"data")

    file_storage = Mock()
    file_storage.upload = AsyncMock(side_effect=S3Error("upload failed"))

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(S3Error):
        await usecase.execute(obj=obj, user_identity=user_identity)
    task_repository.create_task_file.assert_not_called()
    tx_file.commit.assert_not_called()


async def test_task_file_upload_telegram_repository_error_deletes_file() -> None:
    # Arrange
    task_id = types.TaskID(uuid.uuid4())
    user_id = types.UserID(uuid.uuid4())
    user_identity = models.UserIdentity(
        id=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    obj = dto.TaskFileUploadTelegramDTO(
        task_id=task_id,
        files=[
            dto.TaskFileUploadTelegramItemDTO(
                file_id="file-1", typeof=enums.FileType.VIDEO
            )
        ],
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
    tx_check = _build_tx()
    tx_file = _build_tx()

    tm = Mock()
    tm.begin = Mock(side_effect=[tx_check, tx_file])

    task_repository = Mock()
    task_repository.get_task = AsyncMock(return_value=task)
    task_repository.create_task_file = AsyncMock(
        side_effect=errors.TaskRepositoryError("fail")
    )

    authorization_service = Mock()
    authorization_service.is_owner_task = AsyncMock(return_value=True)

    telegram_file_storage = Mock()
    telegram_file_storage.download = AsyncMock(return_value=b"data")

    file_storage = Mock()
    file_storage.upload = AsyncMock()
    file_storage.delete = AsyncMock()

    usecase = TaskFileUploadTelegramUsecase(
        tm=tm,
        file_storage=file_storage,
        task_repository=task_repository,
        authorization_service=authorization_service,
        telegram_file_storage=telegram_file_storage,
        upload_dir_name="work",
        upload_file_ttl=10,
    )

    # Act / Assert
    with pytest.raises(errors.TaskRepositoryError):
        await usecase.execute(obj=obj, user_identity=user_identity)
    file_storage.delete.assert_awaited_once()
    tx_file.commit.assert_not_called()
