import uuid

from pydantic import BaseModel

from common.application import types
from common.domain import enums


class FileTransferSchema(BaseModel):
    id: uuid.UUID
    typeof: str  # TODO TO ENUM?
    path: str


class TaskTransferSchema(BaseModel):
    id: uuid.UUID
    type: enums.TaskType
    params: types.ParamMap
    files: list[FileTransferSchema]
