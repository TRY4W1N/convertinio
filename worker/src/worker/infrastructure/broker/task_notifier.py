from common.application import schemas
from logs import get_logger
from rmqlib import RMQPublisher

logger = get_logger()


class TaskNotifierRMQ:
    def __init__(self, publisher: RMQPublisher) -> None:
        self._publisher = publisher

    async def notify(self, message: schemas.TaskNotifyResult) -> None:
        result_path = _extract_result_path(message.result)
        logger.info(
            "Publish task notification",
            task_id=str(message.id),
            task_type=message.type.name,
            status=message.status.name,
            result_path=result_path,
            has_result=message.result is not None,
        )
        await self._publisher.publish(message=message.model_dump())
        logger.info(
            "Published task notification",
            task_id=str(message.id),
            task_type=message.type.name,
            status=message.status.name,
            result_path=result_path,
            has_result=message.result is not None,
        )


def _extract_result_path(result: schemas.TaskNotifyResultUnion | None) -> str | None:
    if result is None:
        return None
    return result.video_path
