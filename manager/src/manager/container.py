from dishka import AsyncContainer, make_async_container
from dishka.integrations.fastapi import FastapiProvider
from pglib.di_provider import PostgresProvider

from manager.application.usecases.di_provider import UsecaseProvider
from manager.infrastructure.di_provider import InfrastructureProvider
from manager.presentation.di_provider import PresentationProvider


def build_container() -> AsyncContainer:
    return make_async_container(
        FastapiProvider(),
        PostgresProvider(),
        InfrastructureProvider(),
        UsecaseProvider(),
        PresentationProvider(),
    )
