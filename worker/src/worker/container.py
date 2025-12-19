from dishka import AsyncContainer, make_async_container

from worker.application.usecases.di_provider import UsecaseProvider
from worker.infrastructure.di_provider import InfrastructureProvider


def build_container() -> AsyncContainer:
    return make_async_container(
        InfrastructureProvider(),
        UsecaseProvider(),
    )
