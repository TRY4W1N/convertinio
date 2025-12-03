import logging
from collections.abc import Iterable
from typing import Protocol

from faststream.rabbit import RabbitBroker, RabbitExchange, RabbitQueue, RabbitRouter
from faststream.rabbit.types import AioPikaSendableMessage

from rmqlib.config import RMQConfig


class RMQPublisher(Protocol):
    async def publish(self, message: AioPikaSendableMessage) -> None: ...


class RMQBroker:
    def __init__(
        self,
        logger: logging.Logger,
        config: RMQConfig,
        exchange: RabbitExchange,
        queues: Iterable[RabbitQueue],
    ) -> None:
        self._config = config
        self._exchange = exchange
        self._queues = queues
        self._broker = RabbitBroker(
            config.connection_url,
            reconnect_interval=config.broker_reconnect_timeout,
            graceful_timeout=config.graceful_timeout,
            logger=logger,
            log_level=logging.DEBUG,
        )

    def orig_broker(self) -> RabbitBroker:
        return self._broker

    def get_publisher(self, queue: RabbitQueue) -> RMQPublisher:
        return self._broker.publisher(queue=queue, exchange=self._exchange)  # type: ignore[return-value]

    def add_subscriber_routes(self, *routes: RabbitRouter) -> None:
        self._broker.include_routers(*routes)

    async def setup(self) -> None:
        await self._broker.declare_exchange(self._exchange)
        for input_queue in self._queues:
            queue = await self._broker.declare_queue(input_queue)
            await queue.bind(
                exchange=self._exchange.name,
                routing_key=input_queue.routing_key,
            )

    async def start(self) -> None:
        await self._broker.start()

    async def stop(self) -> None:
        await self._broker.stop()
