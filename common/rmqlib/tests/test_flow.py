# import asyncio

# import pytest
# from faststream import AckPolicy, FastStream
# from faststream.rabbit import RabbitMessage, RabbitQueue, RabbitRouter

# from rmq.exchange import ROOT_EXCHANGE
# from rmq.func import make_broker, make_publisher, setup_queues
# from tests.conftest import CONFIG, QUEUE_ARGS

# QUEUE_A = RabbitQueue(  # type: ignore[call-overload]
#     name="test.queue.a",
#     routing_key="a",
#     durable=True,
#     arguments=QUEUE_ARGS,
# )
# QUEUE_B = RabbitQueue(  # type: ignore[call-overload]
#     name="test.queue.b",
#     routing_key="b",
#     durable=True,
#     arguments=QUEUE_ARGS,
# )

# message_counter = 0


# async def test_flow() -> None:
#     print()
#     global message_counter
#     # Arrange
#     payload_a = "aboba message a"
#     payload_b = "aboba message b"

#     broker = make_broker(CONFIG)
#     publisher_a = make_publisher(QUEUE_A, broker=broker)
#     publisher_b = make_publisher(QUEUE_B, broker=broker)

#     router = RabbitRouter()

#     @router.subscriber(QUEUE_A, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR)
#     async def handler_a(event: str, message: RabbitMessage) -> None:
#         global message_counter
#         # print("Handler A", event, type(event))
#         if event != payload_a:
#             await message.nack()
#             pytest.fail("Event A not acknowledged")
#             return
#         message_counter += 1
#         await message.ack()

#     @router.subscriber(QUEUE_B, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR)
#     async def handler_b(event: str, message: RabbitMessage) -> None:
#         global message_counter
#         # print("Handler B", event, type(event))
#         if event != payload_b:
#             await message.nack()
#             pytest.fail("Event B not acknowledged")
#         message_counter += 1
#         await message.ack()

#     broker.include_router(router)

#     app = FastStream(broker)

#     await broker.connect()
#     await broker.declare_exchange(ROOT_EXCHANGE)
#     await setup_queues(QUEUE_A, QUEUE_B, broker=broker)

#     # Act
#     await publisher_a.publish(payload_a, routing_key="a")
#     await publisher_b.publish(payload_b, routing_key="b")

#     try:
#         await asyncio.wait_for(app.run(), timeout=1)
#     except TimeoutError:
#         print("Broker stopped by timeout")
#     finally:
#         await app.stop()

#     assert message_counter == 2
