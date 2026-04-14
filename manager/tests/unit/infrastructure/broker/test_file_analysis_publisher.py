import uuid
from unittest.mock import AsyncMock

import pytest
from common.application import schemas
from common.domain import enums

from manager.application import errors
from manager.infrastructure.broker.file_analysis_publisher import (
    FileAnalysisPublisherRMQ,
)


async def test_file_analysis_publisher_wraps_broker_errors() -> None:
    publisher = AsyncMock()
    publisher.publish = AsyncMock(side_effect=RuntimeError("boom"))
    adapter = FileAnalysisPublisherRMQ(publisher=publisher)

    message = schemas.FileAnalysisProcessingSchema(
        task_id=uuid.uuid4(),
        file_id=uuid.uuid4(),
        file_type=enums.FileType.VIDEO,
        file_path="upload/file.mp4",
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
    )

    with pytest.raises(errors.TaskPublisherError):
        await adapter.publish(message=message)

    publisher.publish.assert_awaited_once_with(message=message.model_dump())
