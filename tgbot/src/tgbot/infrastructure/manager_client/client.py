from collections.abc import Mapping
from typing import Any
from uuid import UUID

import aiohttp
from structlog import get_logger

from tgbot.application.schemas.manager.schemas import (
    TaskCreateRequestSchema,
    TaskCreateResponseSchema,
    TaskGetResponseSchema,
    TaskMarkReadyResponseSchema,
    TaskMarkRejectResponseSchema,
)

logger = get_logger()


class ManagerClientError(RuntimeError):
    def __init__(
        self,
        *,
        status: int,
        message: str,
        payload: Any | None = None,  # noqa: ANN401
    ) -> None:
        super().__init__(message)
        self.status = status
        self.payload = payload


class ManagerClient:
    def __init__(
        self,
        base_url: str,
        base_path: str = "/api",
        session: aiohttp.ClientSession | None = None,
        timeout: aiohttp.ClientTimeout | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._base_path = f"/{base_path.strip('/')}" if base_path else ""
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
    ) -> TaskCreateResponseSchema:
        data = await self._request_json(
            "POST",
            "/task/",
            json=payload.model_dump(mode="json"),
        )
        return TaskCreateResponseSchema.model_validate(data)

    async def task_get(self, task_id: UUID) -> TaskGetResponseSchema:
        data = await self._request_json("GET", f"/task/{task_id}")
        return TaskGetResponseSchema.model_validate(data)

    async def task_mark_ready(self, task_id: UUID) -> TaskMarkReadyResponseSchema:
        data = await self._request_json("POST", f"/task/{task_id}/ready")
        return TaskMarkReadyResponseSchema.model_validate(data)

    async def task_mark_reject(self, task_id: UUID) -> TaskMarkRejectResponseSchema:
        data = await self._request_json("POST", f"/task/{task_id}/reject")
        return TaskMarkRejectResponseSchema.model_validate(data)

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
    ) -> Any:  # noqa: ANN401
        session = await self._ensure_session()
        url = self._url(path)
        try:
            async with session.request(
                method,
                url,
                params=params,
                json=json,
                data=data,
                headers=headers,
            ) as response:
                if response.status >= 400:
                    payload = await self._read_payload(response)
                    logger.error(
                        "Manager API error",
                        status=response.status,
                        method=method,
                        url=url,
                        payload=payload,
                    )
                    message = f"Manager API error {response.status} for {method} {url}"
                    raise ManagerClientError(
                        status=response.status,
                        message=message,
                        payload=payload,
                    )
                return await self._read_payload(response)
        except aiohttp.ClientError:
            logger.exception("Manager API request failed", method=method, url=url)
            raise

    async def _read_payload(self, response: aiohttp.ClientResponse) -> Any:  # noqa: ANN401
        content_type = response.headers.get("Content-Type", "")
        if "application/json" in content_type:
            return await response.json()
        return await response.text()
