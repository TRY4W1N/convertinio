from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.fsm.context import FSMContext
from logs import bind_context_value, clear_log_context


class TaskContextMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Any, dict[str, Any]], Awaitable[Any]],
        event: Any,  # noqa: ANN401
        data: dict[str, Any],
    ) -> Any:  # noqa: ANN401
        state = data.get("state")
        task_id = None
        if isinstance(state, FSMContext):
            state_data = await state.get_data()
            task_id = state_data.get("task_id")
        bind_context_value("task_id", task_id)
        try:
            return await handler(event, data)
        finally:
            clear_log_context("task_id")
