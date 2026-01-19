from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True, frozen=True)
class VideoJoinDTO:
    content: bytes
    created_at: datetime
