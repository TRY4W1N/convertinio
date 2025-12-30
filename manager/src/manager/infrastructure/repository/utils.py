PgErrorType = type[BaseException] | str


def is_pg_err(error: BaseException, error_type: PgErrorType) -> bool:
    exc: BaseException | None = error
    while exc is not None:
        if isinstance(error_type, str):
            if getattr(exc, "sqlstate", None) == error_type:
                return True
        elif isinstance(exc, error_type):
            return True
        exc = exc.__cause__
    return False
