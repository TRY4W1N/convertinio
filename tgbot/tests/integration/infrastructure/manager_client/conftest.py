from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from aiohttp import web

from tgbot.infrastructure.manager_client import ManagerClient


@pytest.fixture()
async def api_server() -> AsyncIterator[tuple[str, str, dict[str, object]]]:
    state: dict[str, object] = {}
    base_path = "/api"
    app = web.Application()

    async def task_create(request: web.Request) -> web.Response:
        payload = await request.json()
        state["task_create_payload"] = payload
        response = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "created_at": datetime.now(tz=UTC).isoformat(),
        }
        return web.json_response(response)

    async def task_get(request: web.Request) -> web.Response:
        task_id = request.match_info["task_id"]
        response = {
            "id": task_id,
            "user_id": str(uuid4()),
            "type": "SUBTITLING",
            "params": {"lang": "ru"},
            "status": "READY_TO_QUEUE",
            "error": None,
            "msg": None,
            "created_at": datetime.now(tz=UTC).isoformat(),
            "updated_at": datetime.now(tz=UTC).isoformat(),
        }
        return web.json_response(response)

    async def task_mark_ready(request: web.Request) -> web.Response:
        task_id = request.match_info["task_id"]
        response = {
            "id": task_id,
            "user_id": str(uuid4()),
            "status": "READY_TO_QUEUE",
        }
        return web.json_response(response)

    async def task_mark_reject(request: web.Request) -> web.Response:
        task_id = request.match_info["task_id"]
        response = {
            "id": task_id,
            "user_id": str(uuid4()),
            "status": "REJECT",
        }
        return web.json_response(response)

    app.router.add_post(f"{base_path}/task/", task_create)
    app.router.add_get(f"{base_path}/task/{{task_id}}", task_get)
    app.router.add_post(f"{base_path}/task/{{task_id}}/ready", task_mark_ready)
    app.router.add_post(f"{base_path}/task/{{task_id}}/reject", task_mark_reject)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="127.0.0.1", port=0)
    await site.start()

    addresses = runner.addresses
    if not addresses:
        raise RuntimeError("Test server did not bind to a socket.")
    port = addresses[0][1]
    base_url = f"http://127.0.0.1:{port}"

    try:
        yield base_url, base_path, state
    finally:
        await runner.cleanup()


@pytest.fixture()
async def manager_client(
    api_server: tuple[str, str, dict[str, object]],
) -> AsyncIterator[ManagerClient]:
    base_url, base_path, _ = api_server
    async with ManagerClient(base_url=base_url, base_path=base_path) as client:
        yield client
