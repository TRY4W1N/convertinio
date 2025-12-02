from typing import Any

from dishka import AsyncContainer
from dishka.integrations import fastapi
from fastapi import FastAPI

from manager.config import ApplicationConfig
from manager.presentation.http.controllers import task_router


def create_fastapi(
    config: ApplicationConfig,
    container: AsyncContainer,
    lifespan: Any,  # noqa: ANN401
) -> FastAPI:
    app = FastAPI(
        title=f"API {config.SERVICE_NAME}",
        version=config.SERVICE_VERSION,
        root_path=config.SERVICE_API_PREFIX,
        lifespan=lifespan,
    )
    app.include_router(task_router)
    fastapi.setup_dishka(container, app=app)
    return app
