from manager.application import dto


class TaskNotifyHandleUsecase:
    def __init__(self) -> None:
        pass

    async def execute(self, obj: dto.TaskNotifyDTO) -> str:
        return f"HANDLE TEST NOTIFY MESSAGE: {obj.task_id}"
