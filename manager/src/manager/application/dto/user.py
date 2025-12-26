import uuid
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class UserRegisterTelegramDTO:
    telegram_user_id: int
    username: str


@dataclass(slots=True, frozen=True)
class UserRegisterWebDTO:
    email: str
    password: str


@dataclass(slots=True, frozen=True)
class TelegramIdentityCreateDTO:
    user_id: uuid.UUID
    telegram_user_id: int
    username: str


@dataclass(slots=True, frozen=True)
class WebIdentityCreateDTO:
    user_id: uuid.UUID
    email: str
    password_hash: str
