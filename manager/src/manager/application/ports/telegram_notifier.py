from typing import Protocol


class TelegramNotifierProto(Protocol):
    async def send_message(self, chat_id: int, message: str) -> None: ...
