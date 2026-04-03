from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Header, HTTPException, Request, Response

from manager.application import errors
from manager.application.usecases import (
    UserGetWebIdentityBySessionUsecase,
    UserRegisterTelegramUsecase,
    UserRegisterWebUsecase,
    UserWebLoginUsecase,
    UserWebLogoutUsecase,
)
from manager.application.usecases.config import UsecaseConfig
from manager.config import ApplicationConfig
from manager.presentation.const import (
    BOT_API_TOKEN_HEADER,
)
from manager.presentation.http.const import (
    ERROR_CODE_INVALID_BOT_TOKEN,
    ERROR_CODE_INVALID_CREDENTIALS,
    ERROR_CODE_MISSING_BOT_TOKEN,
    ERROR_CODE_UNAUTHORIZED,
    ERROR_CODE_USER_ALREADY_EXISTS,
    ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL,
)
from manager.presentation.http.controllers.user.schemas import (
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
    UserRegisterWebRequestSchema,
    UserWebLoginRequestSchema,
    UserWebLoginResponseSchema,
)
from manager.presentation.http.error_responses import (
    error_response,
    validation_error_response,
)

user_router = APIRouter(prefix="/user", tags=["user"], route_class=DishkaRoute)


@user_router.post(
    "/telegram/register",
    responses={
        400: error_response(ERROR_CODE_MISSING_BOT_TOKEN),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        409: error_response(ERROR_CODE_USER_ALREADY_EXISTS),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def user_register_telegram(
    obj: UserRegisterTelegramRequestSchema,
    uc: FromDishka[UserRegisterTelegramUsecase],
    config: FromDishka[ApplicationConfig],
    x_bot_api_token: str = Header(alias=BOT_API_TOKEN_HEADER),
) -> UserRegisterResponseSchema:
    if not x_bot_api_token:
        raise HTTPException(status_code=400, detail=ERROR_CODE_MISSING_BOT_TOKEN)
    if x_bot_api_token != config.API_TOKEN:
        raise HTTPException(status_code=403, detail=ERROR_CODE_INVALID_BOT_TOKEN)
    result = await uc.execute(obj=obj.to_dto())
    return UserRegisterResponseSchema.from_model(
        result, provider_type="telegram", provider_id=str(obj.telegram_user_id)
    )


@user_router.post(
    "/web/register",
    responses={
        409: error_response(ERROR_CODE_USER_ALREADY_EXISTS),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def user_register_web(
    obj: UserRegisterWebRequestSchema,
    uc: FromDishka[UserRegisterWebUsecase],
) -> UserRegisterResponseSchema:
    result = await uc.execute(obj=obj.to_dto())
    return UserRegisterResponseSchema.from_model(
        result, provider_type="web", provider_id=obj.email
    )


@user_router.post(
    "/web/login",
    responses={
        401: error_response(ERROR_CODE_INVALID_CREDENTIALS),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def user_web_login(
    obj: UserWebLoginRequestSchema,
    uc: FromDishka[UserWebLoginUsecase],
    response: Response,
    config: FromDishka[ApplicationConfig],
    usecase_config: FromDishka[UsecaseConfig],
) -> UserWebLoginResponseSchema:
    result = await uc.execute(email=obj.email, password=obj.password)
    response.set_cookie(
        key=config.WEB_SESSION_COOKIE,
        value=result.token,
        httponly=True,
        samesite="lax",
        max_age=usecase_config.WEB_SESSION_TTL_SECONDS,
    )
    return UserWebLoginResponseSchema.from_model(result.identity)


@user_router.get(
    "/web/me",
    responses={
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
    },
)
async def user_web_me(
    request: Request,
    uc: FromDishka[UserGetWebIdentityBySessionUsecase],
    config: FromDishka[ApplicationConfig],
) -> UserWebLoginResponseSchema:
    session_token = request.cookies.get(config.WEB_SESSION_COOKIE)
    if not session_token:
        raise HTTPException(status_code=401, detail=ERROR_CODE_UNAUTHORIZED)
    try:
        identity = await uc.execute(token=session_token)
    except errors.NotFoundError as exc:
        raise HTTPException(status_code=401, detail=ERROR_CODE_UNAUTHORIZED) from exc
    return UserWebLoginResponseSchema.from_model(identity)


@user_router.post(
    "/web/logout",
    status_code=204,
    responses={
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
    },
)
async def user_web_logout(
    request: Request,
    uc: FromDishka[UserWebLogoutUsecase],
    config: FromDishka[ApplicationConfig],
) -> Response:
    session_token = request.cookies.get(config.WEB_SESSION_COOKIE)
    if session_token:
        await uc.execute(token=session_token)

    response = Response(status_code=204)
    response.delete_cookie(
        key=config.WEB_SESSION_COOKIE,
        httponly=True,
        samesite="lax",
    )
    return response
