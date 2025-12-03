from typing import Protocol


# TODO JUST FOR TEST
class TaskPublisherProto(Protocol):
    async def publish(self, message: str) -> None: ...
