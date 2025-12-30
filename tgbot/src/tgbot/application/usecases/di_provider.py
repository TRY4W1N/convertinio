from dishka import Provider, Scope, provide

from tgbot.application import ports
from tgbot.application.usecases.register_telegram import RegisterTelegramUsecase
from tgbot.application.usecases.subtitling import SubtitlingUsecase


class UseCaseProvider(Provider):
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
