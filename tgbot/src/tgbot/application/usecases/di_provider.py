from dishka import Provider, Scope, provide

from tgbot.application import ports
from tgbot.application.usecases.subtitling import SubtitlingUsecase


class UseCaseProvider(Provider):
    @provide(scope=Scope.APP)
    def subtitling_usecase(
        self,
        manager_client: ports.ManagerClientProtocol,
    ) -> SubtitlingUsecase:
        return SubtitlingUsecase(manager_client)
