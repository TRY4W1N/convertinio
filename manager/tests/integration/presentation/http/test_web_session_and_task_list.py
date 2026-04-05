import json
import os
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, cast
from urllib.parse import urlencode

import pytest
from common.application import types as common_types
from common.domain import enums
from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider
from dishka.integrations.fastapi import setup_dishka as fastapi_setup_dishka
from fastapi import FastAPI
from pglib.di_provider import PostgresProvider
from pglib.txmanager.proto import TransactionManagerProto
from starlette.types import Message, Scope

from manager.application import dto, ports
from manager.application.usecases import (
    UserRegisterWebUsecase,
    UserWebLoginUsecase,
)
from manager.application.usecases.config import UsecaseConfig
from manager.application.usecases.di_provider import UsecaseProvider
from manager.config import ApplicationConfig
from manager.domain import types
from manager.infrastructure.di_provider import InfrastructureProvider
from manager.infrastructure.security import PBKDF2PasswordHasher
from manager.presentation.const import BOT_API_TOKEN_HEADER, BOT_TELEGRAM_ID_HEADER
from manager.presentation.di_provider import PresentationProvider
from manager.presentation.http.app import create_fastapi


@dataclass(slots=True, frozen=True)
class ASGIResponse:
    status_code: int
    headers: dict[str, str]
    body: bytes

    def json(self) -> dict[str, Any]:
        if not self.body:
            return {}
        return cast(dict[str, Any], json.loads(self.body))


async def request_app(
    app: FastAPI,
    method: str,
    path: str,
    *,
    query: dict[str, object] | None = None,
    headers: dict[str, str] | None = None,
    cookies: dict[str, str] | None = None,
    json_body: dict[str, object] | None = None,
) -> ASGIResponse:
    body = b""
    request_headers = [(b"host", b"testserver")]

    if json_body is not None:
        body = json.dumps(json_body).encode("utf-8")
        request_headers.extend(
            [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("utf-8")),
            ]
        )

    if headers is not None:
        request_headers.extend(
            [
                (key.lower().encode("utf-8"), value.encode("utf-8"))
                for key, value in headers.items()
            ]
        )

    if cookies:
        cookie_value = "; ".join(f"{key}={value}" for key, value in cookies.items())
        request_headers.append((b"cookie", cookie_value.encode("utf-8")))

    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("utf-8"),
        "query_string": urlencode(query or {}, doseq=True).encode("utf-8"),
        "headers": request_headers,
        "client": ("testclient", 123),
        "server": ("testserver", 80),
        "state": {},
    }

    messages: list[Message] = []
    received = False

    async def receive() -> Message:
        nonlocal received
        if received:
            return {"type": "http.disconnect"}
        received = True
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: Message) -> None:
        messages.append(message)

    await app(scope, receive, send)

    status_code = 500
    response_headers: dict[str, str] = {}
    response_body = b""
    for message in messages:
        if message["type"] == "http.response.start":
            status_code = cast(int, message["status"])
            headers_list = cast(list[tuple[bytes, bytes]], message["headers"])
            response_headers = {
                key.decode("utf-8").lower(): value.decode("utf-8")
                for key, value in headers_list
            }
        if message["type"] == "http.response.body":
            response_body += cast(bytes, message.get("body", b""))

    return ASGIResponse(
        status_code=status_code,
        headers=response_headers,
        body=response_body,
    )


@pytest.fixture()
async def http_app(
    init_migration: object,
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncGenerator[FastAPI]:
    monkeypatch.setenv("API_TOKEN", "test-api-token")
    container: AsyncContainer = make_async_container(
        FastapiProvider(),
        PostgresProvider(),
        InfrastructureProvider(),
        UsecaseProvider(),
        PresentationProvider(),
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
        yield

    app = create_fastapi(config=ApplicationConfig(), lifespan=lifespan)
    fastapi_setup_dishka(container=container, app=app)
    try:
        yield app
    finally:
        await container.close()


async def create_web_session(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
    *,
    email: str,
) -> str:
    password = "secret"
    register_usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=PBKDF2PasswordHasher(),
    )
    login_usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(),
    )
    await register_usecase.execute(
        obj=dto.UserRegisterWebDTO(email=email, password=password)
    )
    login_result = await login_usecase.execute(email=email, password=password)
    return login_result.token


async def create_web_session_with_user(
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
    *,
    email: str,
) -> tuple[types.UserID, str]:
    password = "secret"
    register_usecase = UserRegisterWebUsecase(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        password_hasher=PBKDF2PasswordHasher(),
    )
    login_usecase = UserWebLoginUsecase(
        tm=tm,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        config=UsecaseConfig(),
    )
    user = await register_usecase.execute(
        obj=dto.UserRegisterWebDTO(email=email, password=password)
    )
    login_result = await login_usecase.execute(email=email, password=password)
    return user.id, login_result.token


async def test_user_web_me_returns_identity_for_cookie_session(
    http_app: FastAPI,
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
) -> None:
    token = await create_web_session(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        email="me@example.com",
    )

    response = await request_app(
        http_app,
        "GET",
        "/api/user/web/me",
        cookies={ApplicationConfig().WEB_SESSION_COOKIE: token},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


async def test_user_web_me_does_not_use_telegram_headers(
    http_app: FastAPI,
    tm: TransactionManagerProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await telegram_identity_repository.create(
            tx=tx.to_type(),
            obj=dto.TelegramIdentityCreateDTO(
                user_id=user.id,
                telegram_user_id=777,
                username="tg_user",
            ),
        )
        await tx.commit()

    response = await request_app(
        http_app,
        "GET",
        "/api/user/web/me",
        headers={
            BOT_API_TOKEN_HEADER: os.environ["API_TOKEN"],
            BOT_TELEGRAM_ID_HEADER: "777",
        },
    )

    assert response.status_code == 401
    assert response.json() == {"code": "unauthorized"}


async def test_user_web_logout_is_idempotent_and_clears_cookie(
    http_app: FastAPI,
) -> None:
    response = await request_app(http_app, "POST", "/api/user/web/logout")

    assert response.status_code == 204
    assert "convertinio_session_token=" in response.headers["set-cookie"]


async def test_task_list_supports_telegram_header_auth(
    http_app: FastAPI,
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_repository: ports.UserIdentityRepositoryProto,
    telegram_identity_repository: ports.TelegramIdentityRepositoryProto,
) -> None:
    async with tm.begin() as tx:
        user = await user_repository.create(tx=tx.to_type())
        await telegram_identity_repository.create(
            tx=tx.to_type(),
            obj=dto.TelegramIdentityCreateDTO(
                user_id=user.id,
                telegram_user_id=4242,
                username="tg_tasks",
            ),
        )
        task = await task_repository.create_task(
            tx=tx.to_type(),
            obj=dto.TaskCreateDTO(
                user_id=user.id,
                type=enums.TaskType.SUBTITLING,
                params=common_types.ParamMap({"language": "ru"}),
            ),
        )
        await tx.to_type().execute(
            """
            UPDATE tasks
            SET created_at = $2, updated_at = $2
            WHERE id = $1
            """,
            task.id,
            datetime.now(UTC),
        )
        await tx.commit()

    response = await request_app(
        http_app,
        "GET",
        "/api/task/list",
        query={"limit": 10},
        headers={
            BOT_API_TOKEN_HEADER: os.environ["API_TOKEN"],
            BOT_TELEGRAM_ID_HEADER: "4242",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["id"] == str(task.id)


async def test_task_list_rejects_out_of_range_limit(
    http_app: FastAPI,
) -> None:
    response = await request_app(
        http_app,
        "GET",
        "/api/task/list",
        query={"limit": 0},
    )

    assert response.status_code == 422


async def test_task_files_list_returns_owner_scoped_files_for_web_session(
    http_app: FastAPI,
    tm: TransactionManagerProto,
    task_repository: ports.TaskRepositoryProto,
    user_repository: ports.UserIdentityRepositoryProto,
    web_identity_repository: ports.WebIdentityRepositoryProto,
    user_session_repository: ports.UserSessionRepositoryProto,
) -> None:
    user_id, token = await create_web_session_with_user(
        tm=tm,
        user_repository=user_repository,
        web_identity_repository=web_identity_repository,
        user_session_repository=user_session_repository,
        email="files@example.com",
    )

    async with tm.begin() as tx:
        task = await task_repository.create_task(
            tx=tx.to_type(),
            obj=dto.TaskCreateDTO(
                user_id=user_id,
                type=enums.TaskType.SUBTITLING,
                params=common_types.ParamMap({"font_size": 20}),
            ),
        )
        await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid.uuid4(),
                task_id=task.id,
                typeof=enums.FileType.VIDEO,
                path=f"upload/{task.id}/clip.mp4",
                filename="clip.mp4",
            ),
        )
        await task_repository.create_task_file(
            tx=tx.to_type(),
            obj=dto.TaskFileCreateStorageDTO(
                id=uuid.uuid4(),
                task_id=task.id,
                typeof=enums.FileType.SUBTITLE,
                path=f"upload/{task.id}/captions.srt",
                filename="captions.srt",
            ),
        )
        await tx.commit()

    response = await request_app(
        http_app,
        "GET",
        f"/api/task/{task.id}/files",
        cookies={ApplicationConfig().WEB_SESSION_COOKIE: token},
    )

    assert response.status_code == 200
    body = response.json()
    assert [item["filename"] for item in body["items"]] == ["clip.mp4", "captions.srt"]
    assert [item["typeof"] for item in body["items"]] == ["VIDEO", "SUBTITLE"]
    assert all(item["task_id"] == str(task.id) for item in body["items"])


async def test_task_files_list_requires_web_session(
    http_app: FastAPI,
) -> None:
    response = await request_app(
        http_app,
        "GET",
        f"/api/task/{uuid.uuid4()}/files",
    )

    assert response.status_code == 401
    assert response.json() == {"code": "unauthorized"}
