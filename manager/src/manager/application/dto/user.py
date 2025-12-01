from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class UserRegisterDTO:
    username: str
    telegram_id: int
