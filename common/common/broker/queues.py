from faststream.rabbit import RabbitQueue
from rmqlib import queue_ttl

_QUEUE_TTL = queue_ttl(hours=24)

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

QUEUE_FILE_ANALYSIS_PROCESSING = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.file.analysis.processing",
    routing_key="file.analysis.processing",
    durable=True,
    arguments=_QUEUE_TTL,
)

QUEUE_FILE_ANALYSIS_NOTIFY = RabbitQueue(  # type: ignore[call-overload]
    name="convertinio.file.analysis.notify",
    routing_key="manager.file.analysis.notify",
    durable=True,
    arguments=_QUEUE_TTL,
)
