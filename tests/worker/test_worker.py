import pytest
import magic


from src.usecase.worker import WorkerUseCase
from tests.fixture.video_fixture import test_video
from src.dto.task import TaskListDTO, TaskConvertParamsDTO


def test_convertation_ok(test_video):
    # Arrange
    tl = TaskListDTO(tasks=[TaskConvertParamsDTO(from_fmt="mp4", to_fmt="avi")])
    arrange_video_format = "video/avi"

    # Act
    uc = WorkerUseCase()
    res = uc.execute(video_bytes=test_video, task_list=tl)
    for v in res:
        result_video_format = magic.from_buffer(buffer=v)
        assert result_video_format == arrange_video_format
