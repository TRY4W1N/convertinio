from dataclasses import dataclass
from datetime import datetime

from manager.domain import types


@dataclass(slots=True, frozen=True)
class UserIdentity:
    id: types.UserID
    created_at: datetime
    updated_at: datetime
