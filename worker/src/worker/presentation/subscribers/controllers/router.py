from faststream.rabbit import RabbitRouter

from worker.presentation.subscribers.controllers.file_analysis.router import (
    file_analysis_router,
)
from worker.presentation.subscribers.controllers.processing.router import (
    processing_router,
)

subscribers_router = RabbitRouter()
subscribers_router.include_router(processing_router)
subscribers_router.include_router(file_analysis_router)
