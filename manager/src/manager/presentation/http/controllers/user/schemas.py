from datetime import datetime

from pydantic import BaseModel

from manager.application import dto
from manager.domain import models, types


class UserRegisterTelegramRequestSchema(BaseModel):
    telegram_user_id: int
    username: str

    def to_dto(self) -> dto.UserRegisterTelegramDTO:
        return dto.UserRegisterTelegramDTO(
            telegram_user_id=self.telegram_user_id,
            username=self.username,
        )


class UserRegisterWebRequestSchema(BaseModel):
    email: str
    password: str

    def to_dto(self) -> dto.UserRegisterWebDTO:
        return dto.UserRegisterWebDTO(email=self.email, password=self.password)


class UserWebLoginRequestSchema(BaseModel):
    email: str
    password: str

    def to_dto(self) -> dto.UserWebLoginDTO:
        return dto.UserWebLoginDTO(email=self.email, password=self.password)


class UserRegisterResponseSchema(BaseModel):
    id: types.UserID
    provider_type: str
    provider_id: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(
        cls, model: models.UserIdentity, provider_type: str, provider_id: str
    ) -> "UserRegisterResponseSchema":
        return UserRegisterResponseSchema(
            id=model.id,
            provider_type=provider_type,
            provider_id=provider_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class UserWebLoginResponseSchema(BaseModel):
    user_id: types.UserID
    email: str

    @classmethod
    def from_model(cls, model: models.WebIdentity) -> "UserWebLoginResponseSchema":
        return UserWebLoginResponseSchema(
            user_id=model.user_id,
            email=model.email,
        )
