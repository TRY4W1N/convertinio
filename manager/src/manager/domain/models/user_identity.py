import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True, frozen=True)
class UserIdentity:
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
