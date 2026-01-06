from typing import Any

from fastapi import APIRouter, FastAPI, Request
from logs import bind_context_value, clear_log_context

from manager.config import ApplicationConfig
from manager.presentation.http.controllers import (
    health_router,
    task_router,
    user_router,
)
from manager.presentation.http.error_handling import setup_error_handling


def create_fastapi(
    config: ApplicationConfig,
    lifespan: Any,  # noqa: ANN401
) -> FastAPI:
    app = FastAPI(
        title=f"API {config.SERVICE_NAME}",
        version=config.SERVICE_VERSION,
        lifespan=lifespan,
    )
    setup_error_handling(app)

    @app.middleware("http")
    async def bind_task_context(  # noqa: ANN202
        request: Request,
        call_next: Any,  # noqa: ANN401
    ) -> Any:  # noqa: ANN401
        task_id = request.path_params.get("task_id")
        bind_context_value("task_id", task_id)
        try:
            return await call_next(request)
        finally:
            clear_log_context("task_id")

    api_router = APIRouter(prefix=config.SERVICE_API_PREFIX)
    api_router.include_router(health_router)
    api_router.include_router(task_router)
    api_router.include_router(user_router)
    app.include_router(api_router)
    return app
