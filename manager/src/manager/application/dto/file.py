import uuid
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TaskFileCreateDTO:
    user_id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM
    content_type: str


@dataclass(slots=True, frozen=True)
class TaskFileCreateStorageDTO:
    id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM
    path: str  # S3 path
