import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.domain import types


@dataclass(slots=True, frozen=True)
class UserSession:
    id: uuid.UUID
    user_id: types.UserID
    token_hash: str
    created_at: datetime
    expires_at: datetime
