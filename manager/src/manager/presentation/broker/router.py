from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from rmq.exchange import ROOT_EXCHANGE

from manager.application.ports.task_publisher import TaskPublisherProto
from manager.application.usecases import TaskNotifyHandleUsecase
from manager.infrastructure.broker.queue import QUEUE_TASK_NOTIFY
from manager.presentation.broker.schemas import NotifySchema

notify_router = RabbitRouter()


@notify_router.subscriber(
    QUEUE_TASK_NOTIFY, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def task_notify_handler(
    payload: NotifySchema,
    uc: FromDishka[TaskNotifyHandleUsecase],
    publisher: FromDishka[TaskPublisherProto],
) -> None:
    result = await uc.execute(obj=payload.to_dto())
    print(result)
    await publisher.publish(result)  # TODO JUST FOR TEST
