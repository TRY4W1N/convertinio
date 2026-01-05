from manager.application.dto.file_storage import FileUploadMetadataDTO
from manager.application.dto.task import (
    TaskCreateDTO,
    TaskFileCreateDTO,
    TaskFileCreateStorageDTO,
    TaskFileUploadTelegramDTO,
    TaskFileUploadTelegramItemDTO,
    TaskResultCreateDTO,
    TaskResultKeyDTO,
    TaskResultTelegramSendDTO,
    TaskResultUpdateStatusDTO,
    TaskStatusDTO,
    TaskUpdateStatusDTO,
    TaskUpdateStatusManyDTO,
)
from manager.application.dto.user import (
    TelegramIdentityCreateDTO,
    UserRegisterTelegramDTO,
    UserRegisterWebDTO,
    UserWebLoginDTO,
    WebIdentityCreateDTO,
)

__all__ = [
    "TaskCreateDTO",
    "TaskStatusDTO",
    "TaskFileCreateDTO",
    "TaskFileCreateStorageDTO",
    "TaskFileUploadTelegramDTO",
    "TaskFileUploadTelegramItemDTO",
    "TaskResultCreateDTO",
    "TaskResultKeyDTO",
    "TaskResultUpdateStatusDTO",
    "TaskUpdateStatusDTO",
    "TaskUpdateStatusManyDTO",
    "FileUploadMetadataDTO",
    "UserRegisterTelegramDTO",
    "UserRegisterWebDTO",
    "UserWebLoginDTO",
    "TelegramIdentityCreateDTO",
    "WebIdentityCreateDTO",
    "TaskResultTelegramSendDTO",
]
