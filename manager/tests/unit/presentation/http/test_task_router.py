from fastapi.routing import APIRoute

from manager.presentation.http.controllers.task.router import task_router


def test_task_router_contains_file_analysis_endpoints() -> None:
    routes = {
        (route.path, tuple(sorted(route.methods)))
        for route in task_router.routes
        if isinstance(route, APIRoute)
    }

    assert (
        "/task/{task_id}/files/{file_id}/analysis",
        ("POST",),
    ) in routes
    assert (
        "/task/{task_id}/files/{file_id}/analysis",
        ("GET",),
    ) in routes
    assert (
        "/task/{task_id}/params",
        ("PATCH",),
    ) in routes
