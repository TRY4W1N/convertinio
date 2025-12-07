import uuid

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter

from manager.application.usecases import TaskCreateUsecase, TaskGetUsecase
from manager.presentation.http.controllers.task.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskGetResponseSchema,
)

task_router = APIRouter(prefix="/task", tags=["task"], route_class=DishkaRoute)


@task_router.post("/")
async def task_create(
    schema: TaskCreateRequestSchema, uc: FromDishka[TaskCreateUsecase]
) -> TaskCreateResponseSchema:
    user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")  # TODO MOCK
    result = await uc.execute(schema.to_dto(user_id=user_id))
    return TaskCreateResponseSchema.from_model(result)


@task_router.get("/{task_id}")
async def task_get(
    task_id: uuid.UUID, uc: FromDishka[TaskGetUsecase]
) -> TaskGetResponseSchema:
    user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")  # TODO MOCK
    result = await uc.execute(id=task_id, user_id=user_id)
    return TaskGetResponseSchema.from_model(result)
