from logs import get_logger

from tgbot.application import ports
from tgbot.application.schemas.manager.schemas import (
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
)

logger = get_logger()


class RegisterTelegramUsecase:
    def __init__(self, manager_client: ports.ManagerClientProtocol) -> None:
        self._manager_client = manager_client

    async def register(
        self,
        telegram_user_id: int,
        username: str,
    ) -> UserRegisterResponseSchema:
        logger.debug(
            "RegisterTelegram register",
            telegram_user_id=telegram_user_id,
            username=username,
        )
        payload = UserRegisterTelegramRequestSchema(
            telegram_user_id=telegram_user_id,
            username=username,
        )
        return await self._manager_client.user_register_telegram(payload)
