import shutil
import tempfile
import uuid
from collections.abc import Generator
from pathlib import Path

import pytest

from tests.dto import VideoParametersTestDTO
from worker.domain.enum.task import VideoFormat


@pytest.fixture(scope="function")
def tmp_dir() -> Generator[str, None, None]:
    tmp_dir = Path(tempfile.gettempdir()) / f"video_{uuid.uuid4().hex}"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    yield tmp_dir.as_posix()
    try:
        shutil.rmtree(tmp_dir)
    except Exception as e:
        raise RuntimeError(f"Deleting directory err {e=}") from e


@pytest.fixture
def default_video_params() -> VideoParametersTestDTO:
    return VideoParametersTestDTO(
        video_format=VideoFormat.MP4.value,
        fps=30,
        height=240,
        width=320,
        duration=3,
        is_silent=False,
    )
