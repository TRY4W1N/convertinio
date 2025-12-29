from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter

from manager.application.usecases import (
    UserRegisterTelegramUsecase,
    UserRegisterWebUsecase,
)
from manager.presentation.http.controllers.user.schemas import (
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
    UserRegisterWebRequestSchema,
)

user_router = APIRouter(prefix="/user", tags=["user"], route_class=DishkaRoute)


@user_router.post("/telegram/register")
async def user_register_telegram(
    obj: UserRegisterTelegramRequestSchema,
    uc: FromDishka[UserRegisterTelegramUsecase],
) -> UserRegisterResponseSchema:
    result = await uc.execute(obj=obj.to_dto())
    return UserRegisterResponseSchema.from_model(result)


@user_router.post("/web/register")
async def user_register_web(
    obj: UserRegisterWebRequestSchema,
    uc: FromDishka[UserRegisterWebUsecase],
) -> UserRegisterResponseSchema:
    result = await uc.execute(obj=obj.to_dto())
    return UserRegisterResponseSchema.from_model(result)
