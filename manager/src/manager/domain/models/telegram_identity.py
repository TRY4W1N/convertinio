import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.domain import types


@dataclass(slots=True, frozen=True)
class TelegramIdentity:
    id: uuid.UUID
    user_id: types.UserID
    telegram_user_id: int
    username: str
    created_at: datetime
    updated_at: datetime
