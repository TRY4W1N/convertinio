from enum import Enum


class TaskStatus(Enum):
    CREATED = "CREATED"
    REJECT = "REJECT"
    READY_TO_QUEUE = "READY_TO_QUEUE"
    IN_QUEUE = "IN_QUEUE"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"
