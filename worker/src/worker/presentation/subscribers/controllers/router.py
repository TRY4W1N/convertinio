from faststream.rabbit import RabbitRouter

from worker.src.worker.presentation.subscribers.controllers.processing.router import (
    processing_router,
)

subscribers_router = RabbitRouter()
subscribers_router.include_router(processing_router)
