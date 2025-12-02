from dishka.integrations.faststream import FromDishka, inject
from faststream import AckPolicy
from faststream.rabbit import RabbitRouter
from rmq.exchange import ROOT_EXCHANGE

from manager.application.usecases import TaskNotifyHandleUsecase
from manager.presentation.broker.controllers.notify.schemas import NotifySchema
from manager.presentation.broker.queue import QUEUE_TASK_NOTIFY

notify_router = RabbitRouter()


@notify_router.subscriber(
    QUEUE_TASK_NOTIFY, ROOT_EXCHANGE, ack_policy=AckPolicy.REJECT_ON_ERROR
)
@inject
async def task_notify_handler(
    payload: NotifySchema, uc: FromDishka[TaskNotifyHandleUsecase]
) -> None:
    result = await uc.execute(obj=payload.to_dto())
    print(result)
