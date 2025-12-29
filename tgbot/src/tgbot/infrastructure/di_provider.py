from collections.abc import AsyncIterable

import aiohttp
from dishka import Provider, Scope, provide

from tgbot.application import ports
from tgbot.infrastructure.manager_client import ManagerClient, ManagerClientConfig


class InfrastructureProvider(Provider):
    @provide(scope=Scope.APP)
    def manager_client_config(self) -> ManagerClientConfig:
        return ManagerClientConfig()

    @provide(scope=Scope.APP)
    async def manager_client(
        self,
        manager_client_config: ManagerClientConfig,
    ) -> AsyncIterable[ports.ManagerClientProtocol]:
        timeout = aiohttp.ClientTimeout(
            total=manager_client_config.MANAGER_API_TIMEOUT_SECONDS,
        )
        client = ManagerClient(
            base_url=manager_client_config.MANAGER_API_BASE_URL,
            base_path=manager_client_config.MANAGER_API_BASE_PATH,
            api_token=manager_client_config.MANAGER_API_TOKEN,
            timeout=timeout,
        )
        try:
            yield client
        finally:
            await client.close()
