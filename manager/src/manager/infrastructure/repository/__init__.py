from manager.infrastructure.repository.task_repository import TaskRepositoryPostgres
from manager.infrastructure.repository.telegram_identity_repository import (
    TelegramIdentityRepositoryPostgres,
)
from manager.infrastructure.repository.user_identity_repository import (
    UserIdentityRepositoryPostgres,
)
from manager.infrastructure.repository.user_session_repository import (
    UserSessionRepositoryPostgres,
)
from manager.infrastructure.repository.web_identity_repository import (
    WebIdentityRepositoryPostgres,
)

__all__ = [
    "TaskRepositoryPostgres",
    "UserIdentityRepositoryPostgres",
    "TelegramIdentityRepositoryPostgres",
    "WebIdentityRepositoryPostgres",
    "UserSessionRepositoryPostgres",
]
