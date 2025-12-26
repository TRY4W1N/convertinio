import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True, frozen=True)
class WebIdentity:
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    password_hash: str
    created_at: datetime
    updated_at: datetime
