import uuid
from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, File, Query, UploadFile
from s3lib import FileAsyncIterable

from manager.application.usecases import (
    TaskCreateUsecase,
    TaskFileUploadUsecase,
    TaskGetUsecase,
    TaskMarkReadyUsecase,
    TaskMarkRejectUsecase,
)
from manager.domain import models, types
from manager.presentation.http.controllers.task.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileUploadRequestSchema,
    TaskFileUploadResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
)

task_router = APIRouter(prefix="/task", tags=["task"], route_class=DishkaRoute)


@task_router.post("/")
async def task_create(
    obj: TaskCreateRequestSchema,
    uc: FromDishka[TaskCreateUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskCreateResponseSchema:
    result = await uc.execute(obj=obj.to_dto(user_id=user_identity.id))
    return TaskCreateResponseSchema.from_model(result)


@task_router.get("/{task_id}")
async def task_get(
    task_id: uuid.UUID,
    uc: FromDishka[TaskGetUsecase],
    user_identity: FromDishka[models.UserIdentity],
) -> TaskGetResponseSchema:
    result = await uc.execute(id=types.TaskID(task_id), user_identity=user_identity)
    return TaskGetResponseSchema.from_model(result)


@task_router.post("/{task_id}/upload")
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


@task_router.post("/{task_id}/ready")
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


@task_router.post("/{task_id}/reject")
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
