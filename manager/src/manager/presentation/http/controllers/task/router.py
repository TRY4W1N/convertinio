import uuid
from collections.abc import AsyncIterator
from typing import Annotated
from urllib.parse import quote

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, File, Query, Response, UploadFile
from fastapi.responses import StreamingResponse
from logs import get_logger
from s3lib import FileAsyncIterable

from manager.application.usecases import (
    TaskCreateUsecase,
    TaskDownloadResultUsecase,
    TaskFileAnalysisGetUsecase,
    TaskFileAnalysisStartUsecase,
    TaskFileUploadTelegramUsecase,
    TaskFileUploadUsecase,
    TaskGetUsecase,
    TaskListFilesUsecase,
    TaskListResultsUsecase,
    TaskListUsecase,
    TaskMarkReadyUsecase,
    TaskMarkRejectUsecase,
    TaskUpdateParamsUsecase,
)
from manager.config import ApplicationConfig
from manager.domain import models, types
from manager.presentation.http.const import (
    ERROR_CODE_ANALYSIS_UNSUPPORTED_FILE_TYPE,
    ERROR_CODE_INVALID_BOT_TOKEN,
    ERROR_CODE_INVALID_OPERATION,
    ERROR_CODE_NOT_FOUND,
    ERROR_CODE_RESULT_NOT_READY,
    ERROR_CODE_RESULT_UNAVAILABLE,
    ERROR_CODE_TELEGRAM_FILE_TOO_LARGE,
    ERROR_CODE_UNAUTHORIZED,
    ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL,
    ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID,
)
from manager.presentation.http.controllers.task.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileAnalysisRequestSchema,
    TaskFileAnalysisResponseSchema,
    TaskFileListResponseSchema,
    TaskFileUploadRequestSchema,
    TaskFileUploadResponseSchema,
    TaskFileUploadTelegramRequestSchema,
    TaskFileUploadTelegramResponseSchema,
    TaskGetResponseSchema,
    TaskListResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
    TaskResultListResponseSchema,
    TaskUpdateParamsRequestSchema,
)
from manager.presentation.http.error_responses import (
    error_response,
    validation_error_response,
)

task_router = APIRouter(prefix="/task", tags=["task"], route_class=DishkaRoute)
logger = get_logger()


@task_router.post(
    "/",
    responses={
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_create(
    obj: TaskCreateRequestSchema,
    uc: FromDishka[TaskCreateUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskCreateResponseSchema:
    result = await uc.execute(obj=obj.to_dto(user_id=user_identity.id))
    logger.info(
        "Task created",
        task_id=str(result.id),
        task_type=result.type.name,
    )
    return TaskCreateResponseSchema.from_model(result)


@task_router.get(
    "/list",
    responses={
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_list(
    uc: FromDishka[TaskListUsecase],
    user_identity: FromDishka[models.UserIdentity],
    limit: Annotated[int, Query(ge=1, le=100)],
) -> TaskListResponseSchema:
    result = await uc.execute(user_identity=user_identity, limit=limit)
    return TaskListResponseSchema.from_dto_list(result)


@task_router.get(
    "/{task_id}",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_get(
    task_id: uuid.UUID,
    uc: FromDishka[TaskGetUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskGetResponseSchema:
    result = await uc.execute(id=types.TaskID(task_id), user_identity=user_identity)
    return TaskGetResponseSchema.from_model(result)


@task_router.patch(
    "/{task_id}/params",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(ERROR_CODE_INVALID_OPERATION),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_update_params(
    task_id: uuid.UUID,
    obj: TaskUpdateParamsRequestSchema,
    uc: FromDishka[TaskUpdateParamsUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskGetResponseSchema:
    result = await uc.execute(
        task_id=types.TaskID(task_id),
        params=obj.params,
        user_identity=user_identity,
    )
    return TaskGetResponseSchema.from_model(result)


@task_router.get(
    "/{task_id}/files",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_files_list(
    task_id: uuid.UUID,
    uc: FromDishka[TaskListFilesUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskFileListResponseSchema:
    files = await uc.execute(
        task_id=types.TaskID(task_id),
        user_identity=user_identity,
    )
    return TaskFileListResponseSchema.from_models(files)


@task_router.post(
    "/{task_id}/files/{file_id}/analysis",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(ERROR_CODE_ANALYSIS_UNSUPPORTED_FILE_TYPE),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_file_analysis_start(
    task_id: uuid.UUID,
    file_id: uuid.UUID,
    obj: TaskFileAnalysisRequestSchema,
    response: Response,
    uc: FromDishka[TaskFileAnalysisStartUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskFileAnalysisResponseSchema:
    result = await uc.execute(
        task_id=types.TaskID(task_id),
        file_id=file_id,
        analysis_type=obj.analysis_type,
        user_identity=user_identity,
    )
    response.status_code = 202 if result.created else 200
    return TaskFileAnalysisResponseSchema.from_model(result.analysis)


@task_router.get(
    "/{task_id}/files/{file_id}/analysis",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_file_analysis_get(
    task_id: uuid.UUID,
    file_id: uuid.UUID,
    uc: FromDishka[TaskFileAnalysisGetUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskFileAnalysisResponseSchema:
    result = await uc.execute(
        task_id=types.TaskID(task_id),
        file_id=file_id,
        user_identity=user_identity,
    )
    return TaskFileAnalysisResponseSchema.from_model(result)


@task_router.get(
    "/{task_id}/results",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(ERROR_CODE_RESULT_NOT_READY),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_results_list(
    task_id: uuid.UUID,
    uc: FromDishka[TaskListResultsUsecase],
    user_identity: FromDishka[models.UserIdentity],
    config: FromDishka[ApplicationConfig],
) -> TaskResultListResponseSchema:
    results = await uc.execute(
        task_id=types.TaskID(task_id),
        user_identity=user_identity,
    )
    return TaskResultListResponseSchema.from_models(
        results,
        api_prefix=config.SERVICE_API_PREFIX,
    )


@task_router.get(
    "/{task_id}/results/{result_id}",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(
            f"{ERROR_CODE_RESULT_NOT_READY}|{ERROR_CODE_RESULT_UNAVAILABLE}"
        ),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_result_download(
    task_id: uuid.UUID,
    result_id: uuid.UUID,
    uc: FromDishka[TaskDownloadResultUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> StreamingResponse:
    result_data = await uc.execute(
        task_id=types.TaskID(task_id),
        result_id=result_id,
        user_identity=user_identity,
    )
    filename = result_data.filename
    media_type = result_data.stream.content_type or "application/octet-stream"
    headers = {
        "Content-Disposition": (
            f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quote(filename)}"
        )
    }
    if result_data.stream.content_length is not None:
        headers["Content-Length"] = str(result_data.stream.content_length)

    async def stream_content() -> AsyncIterator[bytes]:
        try:
            async for chunk in result_data.stream:
                yield chunk
        finally:
            await result_data.stream.close()

    return StreamingResponse(
        stream_content(),
        media_type=media_type,
        headers=headers,
    )


@task_router.post(
    "/{task_id}/upload",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(ERROR_CODE_INVALID_OPERATION),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_file_upload(
    task_id: uuid.UUID,
    obj: Annotated[TaskFileUploadRequestSchema, Query()],
    uc: FromDishka[TaskFileUploadUsecase],
    user_identity: FromDishka[models.UserIdentity],
    file: UploadFile = File(...),  # noqa: B008
) -> TaskFileUploadResponseSchema:
    result = await uc.execute(
        obj=obj.to_dto(task_id=types.TaskID(task_id), filename=file.filename),
        file=FileAsyncIterable(file=file),
        user_identity=user_identity,
    )
    return TaskFileUploadResponseSchema.from_model(result)


@task_router.post(
    "/{task_id}/upload/telegram",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        409: error_response(ERROR_CODE_INVALID_OPERATION),
        413: error_response(ERROR_CODE_TELEGRAM_FILE_TOO_LARGE),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_file_upload_telegram(
    task_id: uuid.UUID,
    obj: TaskFileUploadTelegramRequestSchema,
    uc: FromDishka[TaskFileUploadTelegramUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskFileUploadTelegramResponseSchema:
    result = await uc.execute(
        obj=obj.to_dto(task_id=types.TaskID(task_id)),
        user_identity=user_identity,
    )
    return TaskFileUploadTelegramResponseSchema.from_models(result)


@task_router.post(
    "/{task_id}/ready",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_mark_ready(
    task_id: uuid.UUID,
    uc: FromDishka[TaskMarkReadyUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskMarkReadyResponseSchema:
    result = await uc.execute(
        user_identity=user_identity,
        task_id=types.TaskID(task_id),
    )
    return TaskMarkReadyResponseSchema.from_dto(result)


@task_router.post(
    "/{task_id}/reject",
    responses={
        404: error_response(ERROR_CODE_NOT_FOUND),
        400: error_response(ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID),
        401: error_response(ERROR_CODE_UNAUTHORIZED),
        403: error_response(ERROR_CODE_INVALID_BOT_TOKEN),
        500: error_response(ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL),
        422: validation_error_response(),
    },
)
async def task_mark_reject(
    task_id: uuid.UUID,
    uc: FromDishka[TaskMarkRejectUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskMarkRejectResponseSchema:
    result = await uc.execute(
        user_identity=user_identity,
        task_id=types.TaskID(task_id),
    )
    return TaskMarkRejectResponseSchema.from_dto(result)
