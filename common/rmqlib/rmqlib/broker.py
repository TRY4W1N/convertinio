import logging
from collections.abc import Iterable
from typing import Protocol

from faststream.rabbit import RabbitBroker, RabbitExchange, RabbitQueue, RabbitRouter
from faststream.rabbit.types import AioPikaSendableMessage

from rmqlib.config import RMQConfig

logger = logging.getLogger(__name__)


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
            reconnect_interval=config.reconnect_timeout,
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
        logger.debug("Declare exchange", extra={"exchange": self._exchange.name})
        await self._broker.declare_exchange(self._exchange)
        for input_queue in self._queues:
            logger.debug(
                "Declare queue",
                extra={
                    "queue_name": input_queue.name,
                    "queue_routing_key": input_queue.routing_key,
                },
            )
            queue = await self._broker.declare_queue(input_queue)
            await queue.bind(
                exchange=self._exchange.name,
                routing_key=input_queue.routing_key,
            )

    async def start(self) -> None:
        logger.info(
            "RMQ broker start event received",
            extra={
                "url": self._config.connection_url_hidden,
                "prefetch_count": self._config.prefetch_count,
                "reconnect_timeout": self._config.reconnect_timeout,
            },
        )
        await self._broker.start()
        logger.info("RMQ broker started")

    async def stop(self) -> None:
        logger.info("RMQ broker stop event received")
        await self._broker.stop()
        logger.info("Stopped RMQ broker")
