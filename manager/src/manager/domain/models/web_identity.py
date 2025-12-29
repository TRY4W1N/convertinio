import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.domain import types


@dataclass(slots=True, frozen=True)
class WebIdentity:
    id: uuid.UUID
    user_id: types.UserID
    email: str
    created_at: datetime
    updated_at: datetime
