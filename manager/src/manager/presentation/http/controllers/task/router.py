import uuid
from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, File, Query, UploadFile
from logs import get_logger
from s3lib import FileAsyncIterable

from manager.application.usecases import (
    TaskCreateUsecase,
    TaskFileUploadTelegramUsecase,
    TaskFileUploadUsecase,
    TaskGetUsecase,
    TaskMarkReadyUsecase,
    TaskMarkRejectUsecase,
)
from manager.domain import models, types
from manager.presentation.http.const import (
    ERROR_CODE_INVALID_BOT_TOKEN,
    ERROR_CODE_INVALID_OPERATION,
    ERROR_CODE_NOT_FOUND,
    ERROR_CODE_TELEGRAM_FILE_TOO_LARGE,
    ERROR_CODE_UNAUTHORIZED,
    ERROR_CODES_INFRASTRUCTURE_OR_INTERNAL,
    ERROR_CODES_MISSING_HEADERS_OR_INVALID_TELEGRAM_ID,
)
from manager.presentation.http.controllers.task.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileUploadRequestSchema,
    TaskFileUploadResponseSchema,
    TaskFileUploadTelegramRequestSchema,
    TaskFileUploadTelegramResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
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
        obj=obj.to_dto(task_id=types.TaskID(task_id)),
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
