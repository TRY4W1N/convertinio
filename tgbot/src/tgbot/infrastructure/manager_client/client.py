from collections.abc import Mapping
from typing import Any
from uuid import UUID

import aiohttp
from logs import get_logger

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskFileUploadTelegramRequestSchema,
    TaskFileUploadTelegramResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
    UserRegisterResponseSchema,
    UserRegisterTelegramRequestSchema,
)
from tgbot.infrastructure.manager_client.const import (
    HEADER_BOT_API_TOKEN,
    HEADER_BOT_TELEGRAM_ID,
)
from tgbot.infrastructure.manager_client.errors import (
    ManagerClientUnavailableError,
    build_error_message,
    error_class,
    extract_error_code,
    is_known_error_code,
)

logger = get_logger()


class ManagerClient:
    def __init__(
        self,
        base_url: str,
        api_token: str,
        base_path: str = "/api",
        session: aiohttp.ClientSession | None = None,
        timeout: aiohttp.ClientTimeout | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._base_path = f"/{base_path.strip('/')}" if base_path else ""
        self._api_token = api_token
        self._session = session
        self._timeout = timeout
        self._owns_session = session is None

    async def __aenter__(self) -> "ManagerClient":
        await self._ensure_session()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: Any | None,  # noqa: ANN401
    ) -> None:
        await self.close()

    async def close(self) -> None:
        if self._session is not None and self._owns_session:
            await self._session.close()
            self._session = None

    async def task_create(
        self,
        payload: TaskCreateRequestSchema,
        *,
        user_id: int,
    ) -> TaskCreateResponseSchema:
        data = await self._request_json(
            "POST",
            "/task/",
            user_id=user_id,
            json=payload.model_dump(mode="json"),
        )
        return TaskCreateResponseSchema.model_validate(data)

    async def task_get(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskGetResponseSchema:
        data = await self._request_json(
            "GET",
            f"/task/{task_id}",
            user_id=user_id,
        )
        return TaskGetResponseSchema.model_validate(data)

    async def task_mark_ready(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkReadyResponseSchema:
        data = await self._request_json(
            "POST",
            f"/task/{task_id}/ready",
            user_id=user_id,
        )
        return TaskMarkReadyResponseSchema.model_validate(data)

    async def task_mark_reject(
        self,
        task_id: UUID,
        *,
        user_id: int,
    ) -> TaskMarkRejectResponseSchema:
        data = await self._request_json(
            "POST",
            f"/task/{task_id}/reject",
            user_id=user_id,
        )
        return TaskMarkRejectResponseSchema.model_validate(data)

    async def task_file_upload_telegram(
        self,
        task_id: UUID,
        payload: TaskFileUploadTelegramRequestSchema,
        *,
        user_id: int,
    ) -> TaskFileUploadTelegramResponseSchema:
        data = await self._request_json(
            "POST",
            f"/task/{task_id}/upload/telegram",
            user_id=user_id,
            json=payload.model_dump(mode="json"),
        )
        return TaskFileUploadTelegramResponseSchema.model_validate(data)

    async def user_register_telegram(
        self,
        payload: UserRegisterTelegramRequestSchema,
    ) -> UserRegisterResponseSchema:
        data = await self._request_json(
            "POST",
            "/user/telegram/register",
            json=payload.model_dump(mode="json"),
        )
        return UserRegisterResponseSchema.model_validate(data)

    async def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    def _url(self, path: str) -> str:
        return f"{self._base_url}{self._base_path}{path}"

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, str] | None = None,
        json: Any | None = None,  # noqa: ANN401
        data: Any | None = None,  # noqa: ANN401
        headers: Mapping[str, str] | None = None,
        user_id: int | None = None,
    ) -> Any:  # noqa: ANN401
        session = await self._ensure_session()
        url = self._url(path)
        request_headers = {HEADER_BOT_API_TOKEN: self._api_token}
        if headers:
            request_headers.update(headers)
        if path.endswith("/register"):
            pass
        elif user_id is None:
            raise ValueError("user_id is required for manager requests")
        else:
            request_headers[HEADER_BOT_TELEGRAM_ID] = str(user_id)
        try:
            async with session.request(
                method,
                url,
                params=params,
                json=json,
                data=data,
                headers=request_headers,
            ) as response:
                if response.status >= 400:
                    payload = await self._read_payload(response)
                    error_code = extract_error_code(payload)
                    if not is_known_error_code(error_code):
                        logger.error(
                            "Manager API error",
                            status=response.status,
                            method=method,
                            url=url,
                            payload=payload,
                        )
                    message = build_error_message(
                        status=response.status,
                        method=method,
                        url=url,
                        payload=payload,
                        error_code=error_code,
                    )
                    exc_type = error_class(
                        status=response.status,
                        error_code=error_code,
                    )
                    raise exc_type(
                        status=response.status,
                        message=message,
                        payload=payload,
                        error_code=error_code,
                    )
                return await self._read_payload(response)
        except aiohttp.ClientError as exc:
            logger.exception("Manager API request failed", method=method, url=url)
            raise ManagerClientUnavailableError(
                status=0,
                message="Manager service is unavailable",
            ) from exc

    async def _read_payload(self, response: aiohttp.ClientResponse) -> Any:  # noqa: ANN401
        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return await response.json()
        return await response.text()
