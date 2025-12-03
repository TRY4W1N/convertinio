from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from rmqlib import RMQPublisher

from manager.application.usecases import TaskNotifyHandleUsecase
from manager.infrastructure.broker.const import QUEUE_TASK_NOTIFY, ROOT_EXCHANGE
from manager.presentation.subscribers.controllers.notify.schemas import NotifySchema

notify_router = RabbitRouter()


@notify_router.subscriber(
    QUEUE_TASK_NOTIFY, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def task_notify_handler(
    payload: NotifySchema,
    uc: FromDishka[TaskNotifyHandleUsecase],
    publisher: FromDishka[RMQPublisher],
) -> None:
    result = await uc.execute(obj=payload.to_dto())
    print(result)
    await publisher.publish(result)  # TODO JUST FOR TEST
