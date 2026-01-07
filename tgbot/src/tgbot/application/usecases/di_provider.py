from dishka import Provider, Scope, provide

from tgbot.application import ports
from tgbot.application.usecases.compression import CompressionUsecase
from tgbot.application.usecases.convertation import ConvertationUsecase
from tgbot.application.usecases.joining import JoinVideoUsecase
from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase


class UsecaseProvider(Provider):
    @provide(scope=Scope.APP)
    def register_telegram_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> RegisterTelegramUsecase:
        return RegisterTelegramUsecase(manager_client)

    @provide(scope=Scope.APP)
    def subtitling_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> SubtitlingUsecase:
        return SubtitlingUsecase(manager_client)

    @provide(scope=Scope.APP)
    def compression_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> CompressionUsecase:
        return CompressionUsecase(manager_client)

    @provide(scope=Scope.APP)
    def convertation_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> ConvertationUsecase:
        return ConvertationUsecase(manager_client)

    @provide(scope=Scope.APP)
    def joining_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> JoinVideoUsecase:
        return JoinVideoUsecase(manager_client)
