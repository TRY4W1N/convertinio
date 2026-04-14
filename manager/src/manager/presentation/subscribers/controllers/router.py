from faststream.rabbit import RabbitRouter

from manager.presentation.subscribers.controllers.file_analysis_notify.router import (
    file_analysis_notify_router,
)
from manager.presentation.subscribers.controllers.notify.router import notify_router

subscribers_router = RabbitRouter()
subscribers_router.include_router(notify_router)
subscribers_router.include_router(file_analysis_notify_router)
