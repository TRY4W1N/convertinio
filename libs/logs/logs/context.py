from typing import Any

from structlog.contextvars import bind_contextvars, clear_contextvars, unbind_contextvars


def bind_log_context(**kwargs: Any) -> None:  # noqa: ANN401
    filtered = {key: value for key, value in kwargs.items() if value is not None}
    if filtered:
        bind_contextvars(**filtered)


def clear_log_context(*keys: str) -> None:
    if keys:
        unbind_contextvars(*keys)
        return
    clear_contextvars()


def bind_context_value(key: str, value: Any) -> None:  # noqa: ANN401
    if value is None:
        return
    bind_log_context(**{key: str(value)})
