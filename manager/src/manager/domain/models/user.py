import uuid
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class User:
    id: uuid.UUID
    telegram_id: int
    username: str
