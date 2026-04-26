from enum import Enum


class FileAnalysisStatus(Enum):
    READY_TO_QUEUE = "READY_TO_QUEUE"
    IN_QUEUE = "IN_QUEUE"
    PROCESSING = "PROCESSING"
    SUCCESS = "SUCCESS"
    ERROR = "ERROR"
