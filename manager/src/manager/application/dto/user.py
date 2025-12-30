from dataclasses import dataclass

from manager.domain import types


@dataclass(slots=True, frozen=True)
class UserRegisterTelegramDTO:
    telegram_user_id: int
    username: str


@dataclass(slots=True, frozen=True)
class UserRegisterWebDTO:
    email: str
    password: str


@dataclass(slots=True, frozen=True)
class UserWebLoginDTO:
    email: str
    password: str


@dataclass(slots=True, frozen=True)
class TelegramIdentityCreateDTO:
    user_id: types.UserID
    telegram_user_id: int
    username: str


@dataclass(slots=True, frozen=True)
class WebIdentityCreateDTO:
    user_id: types.UserID
    email: str
    password_hash: str
