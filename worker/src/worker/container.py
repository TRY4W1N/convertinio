from dishka import AsyncContainer, make_async_container

from worker.src.worker.application.usecases.di_provider import UsecaseProvider
from worker.src.worker.infrastructure.di_provider import InfrastructureProvider


def build_container() -> AsyncContainer:
    return make_async_container(
        InfrastructureProvider(),
        UsecaseProvider(),
    )
