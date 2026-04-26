import uuid
from unittest.mock import AsyncMock

from common.application import schemas
from common.domain import enums

from worker.presentation.subscribers.controllers.file_analysis.router import (
    _handle_file_analysis_payload,
)


async def test_file_analysis_handler_parses_payload_and_calls_usecase() -> None:
    uc = AsyncMock()
    payload = schemas.FileAnalysisProcessingSchema(
        task_id=uuid.uuid4(),
        file_id=uuid.uuid4(),
        file_type=enums.FileType.VIDEO,
        file_path="upload/file.mp4",
        analysis_type=enums.FileAnalysisType.MEDIA_INFO,
    ).model_dump(mode="json")

    await _handle_file_analysis_payload(payload=payload, uc=uc)

    uc.execute.assert_awaited_once()
