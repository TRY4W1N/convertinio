from dishka import Provider, Scope, provide
from pglib.txmanager.proto import TransactionManagerProto

from manager.application import ports
from manager.application.usecases.config import UsecaseConfig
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


class UsecaseProvider(Provider):
    @provide(scope=Scope.APP)
    def usecase_config(self) -> UsecaseConfig:
        return UsecaseConfig()

    @provide(scope=Scope.APP)
    def task_create(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> TaskCreateUsecase:
        return TaskCreateUsecase(
            tm=pg_transaction_manager, task_repository=task_repository
        )

    @provide(scope=Scope.APP)
    def task_get(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskGetUsecase:
        return TaskGetUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_update_params(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskUpdateParamsUsecase:
        return TaskUpdateParamsUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_list_files(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskListFilesUsecase:
        return TaskListFilesUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_file_analysis_start(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskFileAnalysisStartUsecase:
        return TaskFileAnalysisStartUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_file_analysis_get(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskFileAnalysisGetUsecase:
        return TaskFileAnalysisGetUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_list(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> TaskListUsecase:
        return TaskListUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
        )

    @provide(scope=Scope.APP)
    def task_file_upload(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_storage: ports.FileStorageProto,
        authorization_service: ports.AuthorizationServiceProto,
        usecase_config: UsecaseConfig,
    ) -> TaskFileUploadUsecase:
        return TaskFileUploadUsecase(
            tm=pg_transaction_manager,
            file_storage=file_storage,
            task_repository=task_repository,
            authorization_service=authorization_service,
            upload_dir_name=usecase_config.UPLOAD_DIR_NAME,
            upload_file_ttl=usecase_config.UPLOAD_FILE_TTL,
        )

    @provide(scope=Scope.APP)
    def task_file_upload_telegram(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_storage: ports.FileStorageProto,
        authorization_service: ports.AuthorizationServiceProto,
        telegram_file_storage: ports.TelegramFileStorageProto,
        usecase_config: UsecaseConfig,
    ) -> TaskFileUploadTelegramUsecase:
        return TaskFileUploadTelegramUsecase(
            tm=pg_transaction_manager,
            file_storage=file_storage,
            task_repository=task_repository,
            authorization_service=authorization_service,
            telegram_file_storage=telegram_file_storage,
            upload_dir_name=usecase_config.UPLOAD_DIR_NAME,
            upload_file_ttl=usecase_config.UPLOAD_FILE_TTL,
        )

    @provide(scope=Scope.APP)
    def task_list_results(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskListResultsUsecase:
        return TaskListResultsUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_download_result(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
        file_storage: ports.FileStorageProto,
    ) -> TaskDownloadResultUsecase:
        return TaskDownloadResultUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
            file_storage=file_storage,
        )

    @provide(scope=Scope.APP)
    def task_mark_ready(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskMarkReadyUsecase:
        return TaskMarkReadyUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_mark_reject(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        authorization_service: ports.AuthorizationServiceProto,
    ) -> TaskMarkRejectUsecase:
        return TaskMarkRejectUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            authorization_service=authorization_service,
        )

    @provide(scope=Scope.APP)
    def task_send_processing(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_publisher: ports.TaskPublisherProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> TaskSendProcessingUsecase:
        return TaskSendProcessingUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            task_publisher=task_publisher,
        )

    @provide(scope=Scope.APP)
    def file_analysis_send_processing(
        self,
        pg_transaction_manager: TransactionManagerProto,
        file_analysis_publisher: ports.FileAnalysisPublisherProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> FileAnalysisSendProcessingUsecase:
        return FileAnalysisSendProcessingUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            file_analysis_publisher=file_analysis_publisher,
        )

    @provide(scope=Scope.APP)
    def task_send_result_telegram(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        file_storage: ports.FileStorageProto,
        telegram_file_storage: ports.TelegramFileStorageProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> TaskSendResultTelegramUsecase:
        return TaskSendResultTelegramUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            file_storage=file_storage,
            telegram_file_storage=telegram_file_storage,
            telegram_identity_repository=telegram_identity_repository,
        )

    @provide(scope=Scope.APP)
    def task_notify_handle(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> TaskNotifyHandleUsecase:
        return TaskNotifyHandleUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
            telegram_identity_repository=telegram_identity_repository,
        )

    @provide(scope=Scope.APP)
    def file_analysis_notify_handle(
        self,
        pg_transaction_manager: TransactionManagerProto,
        task_repository: ports.TaskRepositoryProto,
    ) -> FileAnalysisNotifyHandleUsecase:
        return FileAnalysisNotifyHandleUsecase(
            tm=pg_transaction_manager,
            task_repository=task_repository,
        )

    @provide(scope=Scope.APP)
    def user_register_telegram(
        self,
        pg_transaction_manager: TransactionManagerProto,
        user_repository: ports.UserIdentityRepositoryProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> UserRegisterTelegramUsecase:
        return UserRegisterTelegramUsecase(
            tm=pg_transaction_manager,
            user_repository=user_repository,
            telegram_identity_repository=telegram_identity_repository,
        )

    @provide(scope=Scope.APP)
    def user_get_telegram_identity(
        self,
        pg_transaction_manager: TransactionManagerProto,
        telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
    ) -> UserGetTelegramIdentityUsecase:
        return UserGetTelegramIdentityUsecase(
            tm=pg_transaction_manager,
            telegram_identity_repository=telegram_identity_repository,
        )

    @provide(scope=Scope.APP)
    def user_register_web(
        self,
        pg_transaction_manager: TransactionManagerProto,
        user_repository: ports.UserIdentityRepositoryProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        password_hasher: ports.PasswordHasherProto,
    ) -> UserRegisterWebUsecase:
        return UserRegisterWebUsecase(
            tm=pg_transaction_manager,
            user_repository=user_repository,
            web_identity_repository=web_identity_repository,
            password_hasher=password_hasher,
        )

    @provide(scope=Scope.APP)
    def user_get_web_identity(
        self,
        pg_transaction_manager: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
    ) -> UserGetWebIdentityUsecase:
        return UserGetWebIdentityUsecase(
            tm=pg_transaction_manager,
            web_identity_repository=web_identity_repository,
        )

    @provide(scope=Scope.APP)
    def user_get_web_identity_by_session(
        self,
        pg_transaction_manager: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        user_session_repository: ports.UserSessionRepositoryProto,
    ) -> UserGetWebIdentityBySessionUsecase:
        return UserGetWebIdentityBySessionUsecase(
            tm=pg_transaction_manager,
            web_identity_repository=web_identity_repository,
            user_session_repository=user_session_repository,
        )

    @provide(scope=Scope.APP)
    def user_web_logout(
        self,
        pg_transaction_manager: TransactionManagerProto,
        user_session_repository: ports.UserSessionRepositoryProto,
    ) -> UserWebLogoutUsecase:
        return UserWebLogoutUsecase(
            tm=pg_transaction_manager,
            user_session_repository=user_session_repository,
        )

    @provide(scope=Scope.APP)
    def user_web_login(
        self,
        pg_transaction_manager: TransactionManagerProto,
        web_identity_repository: ports.WebIdentityRepositoryProto,
        user_session_repository: ports.UserSessionRepositoryProto,
        usecase_config: UsecaseConfig,
    ) -> UserWebLoginUsecase:
        return UserWebLoginUsecase(
            tm=pg_transaction_manager,
            web_identity_repository=web_identity_repository,
            user_session_repository=user_session_repository,
            config=usecase_config,
        )
