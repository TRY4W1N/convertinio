from unittest.mock import AsyncMock, Mock

from common.domain import enums

from manager.application import dto
from manager.infrastructure.storage.file_storage import FileStorage


async def test_file_storage_upload_passes_metadata() -> None:
    # Arrange
    s3_storage = Mock()
    s3_storage.upload = AsyncMock()
    storage = FileStorage(s3_storage=s3_storage)

    # Act
    await storage.upload(
        path="path",
        content=b"data",
        metadata=dto.FileUploadMetadataDTO(
            file_type=enums.FileType.VIDEO,
            content_type="text/plain",
            ttl_seconds=123,
        ),
    )

    # Assert
    s3_storage.upload.assert_awaited_once_with(
        path="path",
        content=b"data",
        content_type="text/plain",
        ttl_seconds=123,
        metadata={"file_type": enums.FileType.VIDEO.value},
    )


async def test_file_storage_download_stream_passthrough() -> None:
    s3_storage = Mock()
    stream = Mock()
    s3_storage.download_stream = AsyncMock(return_value=stream)
    storage = FileStorage(s3_storage=s3_storage)

    result = await storage.download_stream("result/path")

    assert result is stream
    s3_storage.download_stream.assert_awaited_once_with("result/path")
