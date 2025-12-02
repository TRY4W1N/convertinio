import uuid
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class TaskFilePreloadDTO:
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM


@dataclass(slots=True, frozen=True)
class TaskFileCreateDTO:
    id: uuid.UUID
    task_id: uuid.UUID
    typeof: str  # TODO TO ENUM
    path: str  # S3 path
