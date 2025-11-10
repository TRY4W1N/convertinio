from src.dto.task import TaskCompressParamsDTO, TaskConvertParamsDTO, TaskCuttingParamsDTO, TaskJoiningParamsDTO, TaskListDTO, TaskSubtitlesParamsDTO
from src.usecase.service import check_video_type
from dataclasses import dataclass
from typing import Callable


@dataclass
class HandlerValue:
    func: Callable
    priority: int


class WorkerUseCase:

    @check_video_type
    def execute(self, *, video_bytes: bytes, task_list: TaskListDTO) -> list[bytes]:
        otl = self._order_task_list(task_list=task_list)

        for task in otl:
            task(video_bytes)
    
        return [b'123']
    
    def _order_task_list(self, *, task_list: TaskListDTO) -> list[Callable]:
        handlers = {
            TaskCuttingParamsDTO: HandlerValue(func=self._cut, priority=0),
            TaskJoiningParamsDTO: HandlerValue(func=self._join, priority=1),
            TaskSubtitlesParamsDTO: HandlerValue(func=self._subtitles, priority=2),
            TaskConvertParamsDTO: HandlerValue(func=self._convertation, priority=3),
            TaskCompressParamsDTO: HandlerValue(func=self._compress, priority=4),
        }
        pipeline: list[HandlerValue] = []

        result: dict[Callable, object] = dict()

        for task in task_list.tasks:
            handler = handlers.get(type(task))
            if not handler:
                raise ValueError("There is no task of this type")
            pipeline.append(handler)

        pipeline_sorted = sorted(pipeline, key=lambda h: h.priority)
        res: list[Callable] = [h.func for h in pipeline_sorted]
        
        return res


    def _convertation(self):
        raise NotImplementedError("convert")
    
    def _cut(self):
        raise NotImplementedError("cut")
    
    def _subtitles(self):
        raise NotImplementedError("subtitles")
    
    def _join(self):
        raise NotImplementedError("join")
    
    def _compress(self):
        raise NotImplementedError("compress")