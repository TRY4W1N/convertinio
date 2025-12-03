from faststream.rabbit import RabbitQueue
from rmq.config import QueueArguments

_QUEUE_ARGS = QueueArguments().arguments

# TODO MOVE TO COMMON
QUEUE_TASK_NOTIFY = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.task.notify",
    routing_key="manager.notify",
    durable=True,
    arguments=_QUEUE_ARGS,
)

QUEUE_TASK_ABOBA = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.task.aboba",
    routing_key="manager.aboba",
    durable=True,
    arguments=_QUEUE_ARGS,
)
