import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True, frozen=True)
class TelegramIdentity:
    id: uuid.UUID
    user_id: uuid.UUID
    telegram_user_id: int
    username: str
    created_at: datetime
    updated_at: datetime
