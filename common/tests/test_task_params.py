import pytest
from common.domain.dto import TaskVideoCuttingParamsDTO


def test_task_video_cutting_params_normalizes_to_tenths() -> None:
    dto = TaskVideoCuttingParamsDTO(start_seconds=1, end_seconds=3.26)

    assert dto.start_seconds == 1.0
    assert dto.end_seconds == 3.3


def test_task_video_cutting_params_rejects_invalid_range() -> None:
    with pytest.raises(ValueError):
        TaskVideoCuttingParamsDTO(start_seconds=2.0, end_seconds=2.0)
