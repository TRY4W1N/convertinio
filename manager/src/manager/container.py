from dishka import AsyncContainer, make_async_container
from pglib.di_provider import PostgresProvider

from manager.application.usecases.di_provider import UsecaseProvider
from manager.infrastructure.di_provider import InfrastructureProvider


def build_container() -> AsyncContainer:
    return make_async_container(
        PostgresProvider(),
        InfrastructureProvider(),
        UsecaseProvider(),
    )
