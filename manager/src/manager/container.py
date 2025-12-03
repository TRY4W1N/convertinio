from dishka import AsyncContainer, make_async_container
from faststream.rabbit import RabbitBroker
from pglib.di_provider import PGLibProvider

from manager.application.usecases.di_provider import UsecaseProvider
from manager.infrastructure.di_provider import InfrastructureProvider


def build_container(broker: RabbitBroker) -> AsyncContainer:
    return make_async_container(
        PGLibProvider(),
        InfrastructureProvider(),
        UsecaseProvider(),
        context={RabbitBroker: broker},
    )
