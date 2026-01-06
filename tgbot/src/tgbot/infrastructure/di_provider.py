from collections.abc import AsyncIterable

import aiohttp
from dishka import Provider, Scope, provide
from logs import get_logger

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
        logger = get_logger()
        logger.debug(
            "Manager client config",
            base_url=manager_client_config.API_BASE_URL,
            base_path=manager_client_config.API_BASE_PATH,
            timeout_seconds=manager_client_config.API_TIMEOUT_SECONDS,
        )
        timeout = aiohttp.ClientTimeout(total=manager_client_config.API_TIMEOUT_SECONDS)
        session = aiohttp.ClientSession(timeout=timeout)
        client = ManagerClient(
            session=session,
            base_url=manager_client_config.API_BASE_URL,
            base_path=manager_client_config.API_BASE_PATH,
            api_token=manager_client_config.API_TOKEN,
        )
        try:
            yield client
        finally:
            await client.close()
