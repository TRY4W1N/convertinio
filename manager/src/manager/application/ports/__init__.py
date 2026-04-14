from manager.application.ports.auth_service import AuthorizationServiceProto
from manager.application.ports.file_analysis_publisher import FileAnalysisPublisherProto
from manager.application.ports.file_storage import FileStorageProto
from manager.application.ports.password_hasher import PasswordHasherProto
from manager.application.ports.task_publisher import TaskPublisherProto
from manager.application.ports.task_repository import TaskRepositoryProto
from manager.application.ports.telegram_file_storage import TelegramFileStorageProto
from manager.application.ports.telegram_identity_repository import (
    TelegramIdentityRepositoryProto,
)
from manager.application.ports.telegram_notifier import TelegramNotifierProto
from manager.application.ports.user_identity_repository import (
    UserIdentityRepositoryProto,
)
from manager.application.ports.user_session_repository import (
    UserSessionRepositoryProto,
)
from manager.application.ports.web_identity_repository import WebIdentityRepositoryProto

__all__ = [
    "PasswordHasherProto",
    "FileStorageProto",
    "FileAnalysisPublisherProto",
    "AuthorizationServiceProto",
    "TaskRepositoryProto",
    "UserIdentityRepositoryProto",
    "TaskPublisherProto",
    "TelegramFileStorageProto",
    "TelegramIdentityRepositoryProto",
    "TelegramNotifierProto",
    "WebIdentityRepositoryProto",
    "UserSessionRepositoryProto",
]
