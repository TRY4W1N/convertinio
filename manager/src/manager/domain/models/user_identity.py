import uuid
from dataclasses import dataclass
from datetime import datetime

from manager.domain import enums


@dataclass(slots=True, frozen=True)
class UserIdentity:
    id: uuid.UUID
    provider: enums.IdentityProvider
    created_at: datetime
    updated_at: datetime
