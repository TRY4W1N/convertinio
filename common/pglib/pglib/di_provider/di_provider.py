from collections.abc import AsyncIterable

from asyncpg import Pool
from dishka import Provider, Scope, provide

from pglib.pool import PostgresConfig, make_pool
from pglib.txmanager import TransactionManager
from pglib.txmanager.proto import TransactionManagerProto


class PostgresProvider(Provider):
    @provide(scope=Scope.APP)
    def pg_config(self) -> PostgresConfig:
        """Get Postgres config."""
        return PostgresConfig()

    @provide(scope=Scope.APP)
    async def pg_pool(self, pg_config: PostgresConfig) -> AsyncIterable[Pool]:
        """Get asyncpg connection pool."""
        pool = await make_pool(config=pg_config)

        try:
            yield pool
        finally:
            await pool.close()

    @provide(scope=Scope.APP)
    async def pg_transaction_manager(
        self, pg_pool: Pool
    ) -> AsyncIterable[TransactionManagerProto]:
        yield TransactionManager(pool=pg_pool)
