from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import uuid4

import aiohttp
import pytest
from aiohttp import web

from tgbot.infrastructure.manager_client import ManagerClient
from tgbot.infrastructure.manager_client.const import (
    HEADER_BOT_API_TOKEN,
    HEADER_BOT_TELEGRAM_ID,
)


@pytest.fixture()
async def api_server() -> AsyncIterator[tuple[str, str, dict[str, object]]]:
    state: dict[str, object] = {}
    base_path = "/api"
    app = web.Application()

    def _error_response(key: str) -> web.Response | None:
        error = state.get(key)
        if not isinstance(error, dict):
            return None
        status = int(error.get("status", 500))
        payload = error.get("payload")
        content_type = error.get("content_type")
        if isinstance(payload, dict):
            return web.json_response(payload, status=status)
        if isinstance(payload, str):
            return web.Response(text=payload, status=status, content_type=content_type)
        return web.Response(status=status)

    async def task_create(request: web.Request) -> web.Response:
        error_response = _error_response("task_create_error")
        if error_response is not None:
            return error_response
        payload = await request.json()
        state["task_create_payload"] = payload
        state["task_create_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
        response = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "created_at": datetime.now(tz=UTC).isoformat(),
        }
        return web.json_response(response)

    async def task_get(request: web.Request) -> web.Response:
        error_response = _error_response("task_get_error")
        if error_response is not None:
            return error_response
        task_id = request.match_info["task_id"]
        state["task_get_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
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
        error_response = _error_response("task_mark_ready_error")
        if error_response is not None:
            return error_response
        task_id = request.match_info["task_id"]
        state["task_mark_ready_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
        response = {
            "id": task_id,
            "user_id": str(uuid4()),
            "status": "READY_TO_QUEUE",
        }
        return web.json_response(response)

    async def task_mark_reject(request: web.Request) -> web.Response:
        error_response = _error_response("task_mark_reject_error")
        if error_response is not None:
            return error_response
        task_id = request.match_info["task_id"]
        state["task_mark_reject_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
        response = {
            "id": task_id,
            "user_id": str(uuid4()),
            "status": "REJECT",
        }
        return web.json_response(response)

    async def task_file_upload_telegram(request: web.Request) -> web.Response:
        error_response = _error_response("task_file_upload_telegram_error")
        if error_response is not None:
            return error_response
        task_id = request.match_info["task_id"]
        payload = await request.json()
        state["task_file_upload_telegram_payload"] = payload
        state["task_file_upload_telegram_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
        response = {
            "files": [
                {
                    "id": str(uuid4()),
                    "task_id": task_id,
                    "created_at": datetime.now(tz=UTC).isoformat(),
                    "updated_at": datetime.now(tz=UTC).isoformat(),
                }
                for _ in payload.get("files", [])
            ]
        }
        return web.json_response(response)

    async def user_register_telegram(request: web.Request) -> web.Response:
        error_response = _error_response("user_register_telegram_error")
        if error_response is not None:
            return error_response
        payload = await request.json()
        state["user_register_telegram_payload"] = payload
        state["user_register_telegram_headers"] = {
            HEADER_BOT_API_TOKEN: request.headers.get(HEADER_BOT_API_TOKEN),
            HEADER_BOT_TELEGRAM_ID: request.headers.get(HEADER_BOT_TELEGRAM_ID),
        }
        response = {
            "id": str(uuid4()),
            "provider_type": "TELEGRAM",
            "provider_id": str(payload.get("telegram_user_id", "")),
            "created_at": datetime.now(tz=UTC).isoformat(),
            "updated_at": datetime.now(tz=UTC).isoformat(),
        }
        return web.json_response(response)

    app.router.add_post(f"{base_path}/task/", task_create)
    app.router.add_get(f"{base_path}/task/{{task_id}}", task_get)
    app.router.add_post(f"{base_path}/task/{{task_id}}/ready", task_mark_ready)
    app.router.add_post(f"{base_path}/task/{{task_id}}/reject", task_mark_reject)
    app.router.add_post(
        f"{base_path}/task/{{task_id}}/upload/telegram",
        task_file_upload_telegram,
    )
    app.router.add_post(f"{base_path}/user/telegram/register", user_register_telegram)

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
    session = aiohttp.ClientSession()
    client = ManagerClient(
        base_url=base_url,
        base_path=base_path,
        api_token="token-123",
        session=session,
    )
    try:
        yield client
    finally:
        await client.close()
