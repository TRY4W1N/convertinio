# import asyncio

# import pytest

# from rmq.config import QueueArguments, RMQConfig

# CONFIG = RMQConfig()
# QUEUE_ARGS = QueueArguments().arguments


# @pytest.fixture(scope="session")
# def event_loop() -> asyncio.AbstractEventLoop:
#     try:
#         return asyncio.get_running_loop()
#     except RuntimeError:
#         loop = asyncio.new_event_loop()
#         asyncio.set_event_loop(loop)
#         return loop
