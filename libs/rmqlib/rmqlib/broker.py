import logging
from collections.abc import Iterable
from typing import Protocol

from faststream.rabbit import RabbitBroker, RabbitExchange, RabbitQueue, RabbitRouter
from faststream.rabbit.types import AioPikaSendableMessage

from rmqlib.config import RMQConfig

logger = logging.getLogger(__name__)


class RMQConnectionLifecycleProto(Protocol):
    is_closed: bool
    close_called: bool


class RMQChannelLifecycleProto(Protocol):
    is_closed: bool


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
        self._lifecycle_logging_installed = False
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
        self._install_lifecycle_logging()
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
        self._install_lifecycle_logging()
        logger.info("RMQ broker started")

    async def stop(self) -> None:
        logger.info("RMQ broker stop event received")
        await self._broker.stop()
        logger.info("Stopped RMQ broker")

    def _install_lifecycle_logging(self) -> None:
        if self._lifecycle_logging_installed:
            return

        broker = self._broker
        connection = getattr(broker, "_connection", None)
        channel = getattr(broker, "_channel", None)
        if connection is None or channel is None:
            return

        connection.close_callbacks.add(_log_connection_close)
        connection.reconnect_callbacks.add(_log_connection_reconnect)
        channel.close_callbacks.add(_log_channel_close)
        channel.reopen_callbacks.add(_log_channel_reopen)
        self._lifecycle_logging_installed = True
        logger.info(
            "Installed RMQ lifecycle logging",
            extra={
                "connection_is_closed": connection.is_closed,
                "connection_close_called": connection.close_called,
                "channel_is_closed": channel.is_closed,
            },
        )


async def _log_connection_close(
    connection: RMQConnectionLifecycleProto,
    exc: BaseException | None = None,
) -> None:
    logger.warning(
        "RMQ connection closed",
        extra={
            "connection_is_closed": connection.is_closed,
            "connection_close_called": connection.close_called,
            "exception_type": type(exc).__name__ if exc is not None else None,
            "exception": str(exc) if exc is not None else None,
        },
    )


async def _log_connection_reconnect(
    connection: RMQConnectionLifecycleProto,
) -> None:
    logger.warning(
        "RMQ connection reconnected",
        extra={
            "connection_is_closed": connection.is_closed,
            "connection_close_called": connection.close_called,
        },
    )


async def _log_channel_close(
    channel: RMQChannelLifecycleProto,
    exc: BaseException | None = None,
) -> None:
    logger.warning(
        "RMQ channel closed",
        extra={
            "channel_is_closed": channel.is_closed,
            "exception_type": type(exc).__name__ if exc is not None else None,
            "exception": str(exc) if exc is not None else None,
        },
    )


async def _log_channel_reopen(channel: RMQChannelLifecycleProto) -> None:
    logger.warning(
        "RMQ channel reopened",
        extra={
            "channel_is_closed": channel.is_closed,
        },
    )
