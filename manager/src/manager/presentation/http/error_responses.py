from typing import Any

from pydantic import BaseModel


class ErrorResponseSchema(BaseModel):
    code: str


class ValidationErrorItemSchema(BaseModel):
    loc: list[str | int]
    msg: str
    type: str
    input: Any | None = None


class ValidationErrorResponseSchema(BaseModel):
    detail: list[ValidationErrorItemSchema]


def error_response(code: str) -> dict[str, Any]:
    return {"model": ErrorResponseSchema, "description": f"code: {code}"}


def validation_error_response() -> dict[str, Any]:
    return {
        "model": ValidationErrorResponseSchema,
        "description": "Validation error",
    }
