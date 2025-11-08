import logging

from faststream.rabbit import RabbitBroker, RabbitQueue
from faststream.rabbit.publisher import RabbitPublisher

from rmq.config import RMQConfig
from rmq.exchange import ROOT_EXCHANGE

logger = logging.getLogger(__name__)


def make_broker(config: RMQConfig) -> RabbitBroker:
    return RabbitBroker(
        config.connection_url,
        reconnect_interval=config.broker_reconnect_timeout,
        graceful_timeout=config.graceful_timeout,
        logger=logger,
        log_level=logging.DEBUG,
    )


async def setup_queues(*queues: RabbitQueue, broker: RabbitBroker) -> None:
    for queue in queues:
        queuelib = await broker.declare_queue(queue)
        await queuelib.bind(
            exchange=ROOT_EXCHANGE.name,
            routing_key=queue.routing_key,
        )


def make_publisher(queue: RabbitQueue, broker: RabbitBroker) -> RabbitPublisher:
    publisher = broker.publisher(queue=queue, exchange=ROOT_EXCHANGE)
    return publisher
