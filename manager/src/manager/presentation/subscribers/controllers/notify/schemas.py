import uuid

from pydantic import BaseModel

from manager.application import dto


# TODO
class NotifySchema(BaseModel):
    task_id: uuid.UUID

    def to_dto(self) -> dto.TaskNotifyDTO:
        return dto.TaskNotifyDTO(task_id=self.task_id)
