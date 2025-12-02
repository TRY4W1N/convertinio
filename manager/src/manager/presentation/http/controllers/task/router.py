import uuid

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter

from manager.application.usecases import TaskCreateUsecase
from manager.presentation.http.controllers.task.schemas import (
    TaskCreateSchema,
    TaskSchema,
)

task_router = APIRouter(prefix="/task", tags=["task"], route_class=DishkaRoute)


@task_router.post("/")
async def task_create(
    schema: TaskCreateSchema, uc: FromDishka[TaskCreateUsecase]
) -> TaskSchema:
    user_id = uuid.UUID("00000000-0000-0000-0000-000000000001")  # TODO MOCK
    result = await uc.execute(schema.to_dto(user_id=user_id))
    return TaskSchema.from_model(result)
