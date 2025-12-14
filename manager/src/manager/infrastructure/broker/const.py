from faststream.rabbit import ExchangeType, RabbitExchange, RabbitQueue
from rmqlib import queue_ttl

# TODO MOVE TO COMMON

_QUEUE_TTL = queue_ttl(hours=12)

QUEUE_TASK_NOTIFY = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.task.notify",
    routing_key="manager.notify",
    durable=True,
    arguments=_QUEUE_TTL,
)

QUEUE_TASK_PROCESSING = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.task.processing",
    routing_key="task.processing",
    durable=True,
    arguments=_QUEUE_TTL,
)

ROOT_EXCHANGE = RabbitExchange(
    name="convertinio",
    type=ExchangeType.TOPIC,
    durable=True,
    auto_delete=False,
)
