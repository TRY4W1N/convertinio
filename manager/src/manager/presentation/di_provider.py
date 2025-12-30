from dishka import Provider, Scope, provide
from fastapi import HTTPException, Request

from manager.application import errors
from manager.application.usecases import (
    UserGetTelegramIdentityUsecase,
    UserGetWebIdentityBySessionUsecase,
)
from manager.config import ApplicationConfig
from manager.domain import models
from manager.presentation.const import (
    BOT_API_TOKEN_HEADER,
    BOT_TELEGRAM_ID_HEADER,
)
from manager.presentation.http.const import (
    ERROR_CODE_INVALID_BOT_TOKEN,
    ERROR_CODE_INVALID_TELEGRAM_ID,
    ERROR_CODE_MISSING_BOT_HEADERS,
    ERROR_CODE_UNAUTHORIZED,
)


class PresentationProvider(Provider):
    @provide(scope=Scope.APP)
    def app_config(self) -> ApplicationConfig:
        return ApplicationConfig()

    @provide(scope=Scope.REQUEST)
    async def user_identity(
        self,
        request: Request,
        config: ApplicationConfig,
        user_get_web_identity_by_session: UserGetWebIdentityBySessionUsecase,
        user_get_telegram_identity: UserGetTelegramIdentityUsecase,
    ) -> models.UserIdentity:
        bot_token = request.headers.get(BOT_API_TOKEN_HEADER)
        bot_telegram_id = request.headers.get(BOT_TELEGRAM_ID_HEADER)

        if bot_token or bot_telegram_id:
            if not bot_token or not bot_telegram_id:
                raise HTTPException(
                    status_code=400, detail=ERROR_CODE_MISSING_BOT_HEADERS
                )
            if bot_token != config.API_TOKEN:
                raise HTTPException(status_code=403, detail=ERROR_CODE_INVALID_BOT_TOKEN)
            try:
                telegram_user_id = int(bot_telegram_id)
            except ValueError as exc:
                raise HTTPException(
                    status_code=400, detail=ERROR_CODE_INVALID_TELEGRAM_ID
                ) from exc
            try:
                telegram_identity = await user_get_telegram_identity.execute(
                    telegram_user_id=telegram_user_id
                )
            except errors.NotFoundError as exc:
                raise HTTPException(
                    status_code=401, detail=ERROR_CODE_UNAUTHORIZED
                ) from exc
            return models.UserIdentity(
                id=telegram_identity.user_id,
                created_at=telegram_identity.created_at,
                updated_at=telegram_identity.updated_at,
            )

        session_token = request.cookies.get(config.WEB_SESSION_COOKIE)
        if not session_token:
            raise HTTPException(status_code=401, detail=ERROR_CODE_UNAUTHORIZED)
        try:
            web_identity = await user_get_web_identity_by_session.execute(
                token=session_token
            )
        except errors.NotFoundError as exc:
            raise HTTPException(status_code=401, detail=ERROR_CODE_UNAUTHORIZED) from exc
        return models.UserIdentity(
            id=web_identity.user_id,
            created_at=web_identity.created_at,
            updated_at=web_identity.updated_at,
        )
