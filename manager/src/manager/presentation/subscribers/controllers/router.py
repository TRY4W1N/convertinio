from faststream.rabbit import RabbitRouter

from manager.presentation.subscribers.controllers.notify.router import notify_router

subscribers_router = RabbitRouter()
subscribers_router.include_router(notify_router)
