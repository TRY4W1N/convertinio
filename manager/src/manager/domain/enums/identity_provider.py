from enum import Enum


class IdentityProvider(str, Enum):
    TELEGRAM = "TELEGRAM"
    WEB = "WEB"
