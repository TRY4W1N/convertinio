from manager.application.usecases.di_provider import UsecaseProvider
from manager.application.usecases.file_analysis_notify_handler import (
    FileAnalysisNotifyHandleUsecase,
)
from manager.application.usecases.file_analysis_send_processing import (
    FileAnalysisSendProcessingUsecase,
)
from manager.application.usecases.task_create import TaskCreateUsecase
from manager.application.usecases.task_download_result import TaskDownloadResultUsecase
from manager.application.usecases.task_file_analysis_get import (
    TaskFileAnalysisGetUsecase,
)
from manager.application.usecases.task_file_analysis_start import (
    TaskFileAnalysisStartUsecase,
)
from manager.application.usecases.task_file_upload import TaskFileUploadUsecase
from manager.application.usecases.task_file_upload_telegram import (
    TaskFileUploadTelegramUsecase,
)
from manager.application.usecases.task_get import TaskGetUsecase
from manager.application.usecases.task_list import TaskListUsecase
from manager.application.usecases.task_list_files import TaskListFilesUsecase
from manager.application.usecases.task_list_results import TaskListResultsUsecase
from manager.application.usecases.task_mark_ready import TaskMarkReadyUsecase
from manager.application.usecases.task_mark_reject import TaskMarkRejectUsecase
from manager.application.usecases.task_notify_handler import TaskNotifyHandleUsecase
from manager.application.usecases.task_send_processing import TaskSendProcessingUsecase
from manager.application.usecases.task_send_result_telegram import (
    TaskSendResultTelegramUsecase,
)
from manager.application.usecases.task_update_params import TaskUpdateParamsUsecase
from manager.application.usecases.user_get_telegram_identity import (
    UserGetTelegramIdentityUsecase,
)
from manager.application.usecases.user_get_web_identity import UserGetWebIdentityUsecase
from manager.application.usecases.user_get_web_identity_by_session import (
    UserGetWebIdentityBySessionUsecase,
)
from manager.application.usecases.user_register_telegram import (
    UserRegisterTelegramUsecase,
)
from manager.application.usecases.user_register_web import UserRegisterWebUsecase
from manager.application.usecases.user_web_login import UserWebLoginUsecase
from manager.application.usecases.user_web_logout import UserWebLogoutUsecase

__all__ = [
    "UsecaseProvider",
    "FileAnalysisNotifyHandleUsecase",
    "FileAnalysisSendProcessingUsecase",
    "TaskCreateUsecase",
    "TaskDownloadResultUsecase",
    "TaskNotifyHandleUsecase",
    "TaskGetUsecase",
    "TaskListFilesUsecase",
    "TaskFileAnalysisGetUsecase",
    "TaskFileAnalysisStartUsecase",
    "TaskListUsecase",
    "TaskListResultsUsecase",
    "TaskFileUploadUsecase",
    "TaskFileUploadTelegramUsecase",
    "TaskMarkReadyUsecase",
    "TaskMarkRejectUsecase",
    "TaskSendProcessingUsecase",
    "TaskSendResultTelegramUsecase",
    "TaskUpdateParamsUsecase",
    "UserGetTelegramIdentityUsecase",
    "UserGetWebIdentityUsecase",
    "UserGetWebIdentityBySessionUsecase",
    "UserRegisterTelegramUsecase",
    "UserRegisterWebUsecase",
    "UserWebLoginUsecase",
    "UserWebLogoutUsecase",
]
