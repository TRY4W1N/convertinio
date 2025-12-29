import uuid
from datetime import datetime

from pydantic import BaseModel

from manager.application import dto
from manager.domain import models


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


class UserRegisterResponseSchema(BaseModel):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, model: models.UserIdentity) -> "UserRegisterResponseSchema":
        return UserRegisterResponseSchema(
            id=model.id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
