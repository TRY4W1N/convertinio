from typing import Any

from tgbot.application.schemas.manager.schemas import (
    ErrorResponseSchema,
    ValidationErrorResponseSchema,
)

_ERROR_MESSAGES: dict[str, str] = {
    "missing_bot_headers": "Missing required bot headers.",
    "invalid_telegram_id": "Invalid Telegram user id.",
    "unauthorized": "Unauthorized request.",
    "invalid_bot_token": "Invalid bot token.",
    "missing_bot_token": "Missing bot token.",
    "not_found": "Requested resource was not found.",
    "invalid_operation": "Invalid operation for current task state.",
    "telegram_file_too_large": "Telegram file is too large to process.",
    "user_already_exists": "User already exists.",
    "invalid_credentials": "Invalid credentials.",
    "infrastructure_error": "Infrastructure error in manager service.",
    "internal_error": "Internal error in manager service.",
}


class ManagerClientError(RuntimeError):
    def __init__(
        self,
        *,
        status: int,
        message: str,
        payload: Any | None = None,  # noqa: ANN401
        error_code: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.payload = payload
        self.error_code = error_code


class ManagerClientMissingBotHeadersError(ManagerClientError):
    pass


class ManagerClientInvalidTelegramIdError(ManagerClientError):
    pass


class ManagerClientUnauthorizedError(ManagerClientError):
    pass


class ManagerClientInvalidBotTokenError(ManagerClientError):
    pass


class ManagerClientMissingBotTokenError(ManagerClientError):
    pass


class ManagerClientNotFoundError(ManagerClientError):
    pass


class ManagerClientInvalidOperationError(ManagerClientError):
    pass


class ManagerClientTelegramFileTooLargeError(ManagerClientError):
    pass


class ManagerClientUserAlreadyExistsError(ManagerClientError):
    pass


class ManagerClientInvalidCredentialsError(ManagerClientError):
    pass


class ManagerClientInfrastructureError(ManagerClientError):
    pass


class ManagerClientInternalError(ManagerClientError):
    pass


class ManagerClientValidationError(ManagerClientError):
    pass


class ManagerClientUnavailableError(ManagerClientError):
    pass


class ManagerClientTimeoutError(ManagerClientUnavailableError):
    pass


_ERROR_CLASSES: dict[str, type[ManagerClientError]] = {
    "missing_bot_headers": ManagerClientMissingBotHeadersError,
    "invalid_telegram_id": ManagerClientInvalidTelegramIdError,
    "unauthorized": ManagerClientUnauthorizedError,
    "invalid_bot_token": ManagerClientInvalidBotTokenError,
    "missing_bot_token": ManagerClientMissingBotTokenError,
    "not_found": ManagerClientNotFoundError,
    "invalid_operation": ManagerClientInvalidOperationError,
    "telegram_file_too_large": ManagerClientTelegramFileTooLargeError,
    "user_already_exists": ManagerClientUserAlreadyExistsError,
    "invalid_credentials": ManagerClientInvalidCredentialsError,
    "infrastructure_error": ManagerClientInfrastructureError,
    "internal_error": ManagerClientInternalError,
}


def extract_error_code(payload: Any | None) -> str | None:  # noqa: ANN401
    if isinstance(payload, dict) and "code" in payload:
        try:
            return ErrorResponseSchema.model_validate(payload).code
        except Exception:  # noqa: BLE001
            return payload.get("code")
    return None


def build_error_message(
    *,
    status: int,
    method: str,
    url: str,
    payload: Any | None,  # noqa: ANN401
    error_code: str | None,
) -> str:
    if error_code and error_code in _ERROR_MESSAGES:
        return _ERROR_MESSAGES[error_code]
    if status == 422 and isinstance(payload, dict):
        try:
            validation = ValidationErrorResponseSchema.model_validate(payload)
        except Exception:  # noqa: BLE001
            validation = None
        if validation and validation.detail:
            details = [
                f"{'.'.join(str(part) for part in item.loc)}: {item.msg}"
                for item in validation.detail
            ]
            return "Validation error: " + "; ".join(details)
        return "Validation error."
    if isinstance(payload, str) and payload:
        return payload
    return f"Manager API error {status} for {method} {url}"


def error_class(
    *,
    status: int,
    error_code: str | None,
) -> type[ManagerClientError]:
    if error_code and error_code in _ERROR_CLASSES:
        return _ERROR_CLASSES[error_code]
    if status == 422:
        return ManagerClientValidationError
    return ManagerClientError


def is_known_error_code(error_code: str | None) -> bool:
    return error_code is not None and error_code in _ERROR_CLASSES
