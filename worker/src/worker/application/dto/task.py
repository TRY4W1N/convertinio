import uuid

from common.domain import enums
from pydantic import BaseModel


# TODO MOVE TO COMMON
class TaskNotifySchema(BaseModel):
    id: uuid.UUID
    status: enums.TaskStatus
