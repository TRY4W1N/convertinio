from dishka import AsyncContainer, make_async_container

from tgbot.infrastructure.di_provider import InfrastructureProvider


def build_container() -> AsyncContainer:
    return make_async_container(
        InfrastructureProvider(),
    )
