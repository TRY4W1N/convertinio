from collections.abc import Awaitable, Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from logs import get_logger
from starlette.responses import Response

from manager.application import errors
from manager.presentation.http.const import (
    ERROR_CODE_ANALYSIS_UNSUPPORTED_FILE_TYPE,
    ERROR_CODE_HTTP_ERROR,
    ERROR_CODE_INFRASTRUCTURE_ERROR,
    ERROR_CODE_INTERNAL_ERROR,
    ERROR_CODE_INVALID_CREDENTIALS,
    ERROR_CODE_INVALID_OPERATION,
    ERROR_CODE_INVALID_TASK_PARAMS,
    ERROR_CODE_NOT_FOUND,
    ERROR_CODE_RESULT_NOT_READY,
    ERROR_CODE_RESULT_UNAVAILABLE,
    ERROR_CODE_TELEGRAM_FILE_TOO_LARGE,
    ERROR_CODE_USER_ALREADY_EXISTS,
)

logger = get_logger()


def _code_response(status_code: int, code: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code})


def setup_error_handling(app: FastAPI) -> None:
    @app.middleware("http")
    async def unexpected_exception_handler(  # noqa: ANN202
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        try:
            return await call_next(request)
        except (
            errors.NotFoundError,
            errors.UserAlreadyExistsError,
            errors.InvalidCredentialsError,
            errors.InvalidOperationError,
            errors.AnalysisUnsupportedFileTypeError,
            errors.InvalidTaskParamsError,
            errors.TaskRepositoryError,
            errors.UserRepositoryError,
            errors.TaskPublisherError,
            errors.TelegramFileError,
            errors.TelegramFileTooLargeError,
            errors.ResultNotReadyError,
            errors.ResultUnavailableError,
            HTTPException,
            RequestValidationError,
        ):
            raise
        except Exception as exc:  # noqa: BLE001
            logger.exception(
                "Unhandled exception while processing request", exc_info=exc
            )
            return _code_response(status_code=500, code=ERROR_CODE_INTERNAL_ERROR)

    @app.exception_handler(errors.NotFoundError)
    async def not_found_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.NotFoundError,
    ) -> JSONResponse:
        return _code_response(status_code=404, code=ERROR_CODE_NOT_FOUND)

    @app.exception_handler(errors.UserAlreadyExistsError)
    async def user_already_exists_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.UserAlreadyExistsError,
    ) -> JSONResponse:
        return _code_response(status_code=409, code=ERROR_CODE_USER_ALREADY_EXISTS)

    @app.exception_handler(errors.InvalidCredentialsError)
    async def invalid_credentials_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.InvalidCredentialsError,
    ) -> JSONResponse:
        return _code_response(status_code=401, code=ERROR_CODE_INVALID_CREDENTIALS)

    @app.exception_handler(errors.InvalidOperationError)
    async def invalid_operation_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.InvalidOperationError,
    ) -> JSONResponse:
        return _code_response(status_code=409, code=ERROR_CODE_INVALID_OPERATION)

    @app.exception_handler(errors.AnalysisUnsupportedFileTypeError)
    async def analysis_unsupported_file_type_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.AnalysisUnsupportedFileTypeError,
    ) -> JSONResponse:
        return _code_response(
            status_code=409,
            code=ERROR_CODE_ANALYSIS_UNSUPPORTED_FILE_TYPE,
        )

    @app.exception_handler(errors.InvalidTaskParamsError)
    async def invalid_task_params_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.InvalidTaskParamsError,
    ) -> JSONResponse:
        return _code_response(status_code=422, code=ERROR_CODE_INVALID_TASK_PARAMS)

    @app.exception_handler(errors.ResultNotReadyError)
    async def result_not_ready_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.ResultNotReadyError,
    ) -> JSONResponse:
        return _code_response(status_code=409, code=ERROR_CODE_RESULT_NOT_READY)

    @app.exception_handler(errors.ResultUnavailableError)
    async def result_unavailable_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.ResultUnavailableError,
    ) -> JSONResponse:
        return _code_response(status_code=409, code=ERROR_CODE_RESULT_UNAVAILABLE)

    @app.exception_handler(errors.TaskRepositoryError)
    async def task_repository_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.TaskRepositoryError,
    ) -> JSONResponse:
        return _code_response(status_code=500, code=ERROR_CODE_INFRASTRUCTURE_ERROR)

    @app.exception_handler(errors.UserRepositoryError)
    async def user_repository_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.UserRepositoryError,
    ) -> JSONResponse:
        return _code_response(status_code=500, code=ERROR_CODE_INFRASTRUCTURE_ERROR)

    @app.exception_handler(errors.TaskPublisherError)
    async def task_publisher_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.TaskPublisherError,
    ) -> JSONResponse:
        return _code_response(status_code=500, code=ERROR_CODE_INFRASTRUCTURE_ERROR)

    @app.exception_handler(errors.TelegramFileError)
    async def telegram_file_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.TelegramFileError,
    ) -> JSONResponse:
        return _code_response(status_code=500, code=ERROR_CODE_INFRASTRUCTURE_ERROR)

    @app.exception_handler(errors.TelegramFileTooLargeError)
    async def telegram_file_too_large_error_handler(  # noqa: ANN202
        _request: Request,
        _exc: errors.TelegramFileTooLargeError,
    ) -> JSONResponse:
        return _code_response(status_code=413, code=ERROR_CODE_TELEGRAM_FILE_TOO_LARGE)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(  # noqa: ANN202
        _request: Request,
        exc: HTTPException,
    ) -> JSONResponse:
        code = exc.detail if isinstance(exc.detail, str) else ERROR_CODE_HTTP_ERROR
        return _code_response(status_code=exc.status_code, code=code)
