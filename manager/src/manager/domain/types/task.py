import uuid
from typing import NewType

TaskID = NewType("TaskID", uuid.UUID)
