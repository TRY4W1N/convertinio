from typing import Any

from fastapi import FastAPI

from manager.config import ApplicationConfig
from manager.presentation.http.controllers import task_router, user_router


def create_fastapi(
    config: ApplicationConfig,
    lifespan: Any,  # noqa: ANN401
) -> FastAPI:
    app = FastAPI(
        title=f"API {config.SERVICE_NAME}",
        version=config.SERVICE_VERSION,
        root_path=config.SERVICE_API_PREFIX,
        lifespan=lifespan,
    )
    app.include_router(task_router)
    app.include_router(user_router)
    return app
